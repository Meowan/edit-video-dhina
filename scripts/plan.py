import json, os, sys, subprocess, numpy as np, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from track import track, interp
S = sys.argv[1]; SRC = f"{S}/src"; DET = f"{S}/det"
FPS = 30; BEAT = 60/128
def bf(b): return int(round(b*BEAT*FPS))
def meta(name):
    p = f"{SRC}/{name}.MOV"
    o = json.loads(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:format_tags=creation_time","-of","json",p],capture_output=True,text=True).stdout)["format"]
    t = dt.datetime.fromisoformat(o["tags"]["creation_time"].replace("Z","+00:00")).timestamp()
    return float(o["duration"]), t
def best_window(tr, win, mode="A"):
    n = len(tr); h = tr[:,2]; top = tr[:,3]; bot = tr[:,4]; cx = tr[:,0]
    s = np.nan_to_num(np.minimum(h, 0.7))
    full = (top > 0.015) & (bot < 0.985)
    s = s * np.where(full, 1.0, 0.7) * np.where(np.abs(np.nan_to_num(cx,nan=0.5)-0.5) < 0.28, 1.0, 0.5)
    dh = np.zeros(n); dh[:-2] = np.nan_to_num(h[2:]-h[:-2])
    s = s * np.where(dh >= -0.015, 1.0, 0.6)   # prefer approaching (front facing)
    s[np.isnan(h)] = 0
    w = max(1, int(round(win*5))); lo = 2; hi = n - w - 1
    if hi <= lo: return 0.0, 0.0
    sc = [s[i:i+w].mean() - 0.3*np.isnan(h[i:i+w]).mean() for i in range(lo, hi)]
    i = int(np.argmax(sc)); return (lo+i)/5, float(sc[i])
names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".MOV"))
A = [n for n in names if n.startswith("IMG_2") and n not in ("IMG_2482","IMG_2483")]
Bc = [n for n in names if n.startswith("IMG_0")]
info = {}
for n in A + Bc:
    d, t = meta(n); tr = track(f"{DET}/{n}.json")
    info[n] = dict(dur=d, t0=t, tr=tr)
TOTAL = 192; INTRO = 8; OUTRO = 8
nA = len(A); body = TOTAL - INTRO - OUTRO
# B-cam: evaluate quality (slow-mo 0.5x, 4 beats out = 0.94 s src)
bq = []
for n in Bc:
    st, sc = best_window(interp(info[n]["tr"]), 4*BEAT*0.5 + 0.3)
    bq.append((sc, n, st))
bq.sort(reverse=True)
spare = body - 2*nA
print("A clips", nA, "spare beats", spare, file=sys.stderr)
for q in bq: print("B", q, file=sys.stderr)
nb4 = spare // 4; extra = spare - 4*nb4
Bsel = [q for q in bq[:nb4] if q[0] > 0.2]
# leftover beats -> give to 2-beat B shots or lengthen A hero shots
items = []
for n in A:
    items.append(dict(kind="A", src=n, t=info[n]["t0"]))
for sc, n, st in Bsel:
    items.append(dict(kind="B", src=n, t=info[n]["t0"] + st, bst=st))
items.sort(key=lambda x: x["t"])
used = 2*nA + 4*len(Bsel); left = body - used
# distribute leftover: extend best-scoring A shots to 3 beats? keep even: make some A shots 4-beat "double" shots
Ascores = []
for it in items:
    it["beats"] = 4 if it["kind"] == "B" else 2
    if it["kind"] == "A":
        st, sc = best_window(interp(info[it["src"]]["tr"]), 2*BEAT+0.4); Ascores.append((sc, it["src"]))
Ascores.sort(reverse=True)
hero = set(n for _, n in Ascores[:left//2])
for it in items:
    if it["src"] in hero: it["beats"] = 4
shots = []
b = 0
shots.append(dict(kind="intro", src="IMG_2483", st=1.0, b0=0, b1=INTRO, speed=1.0, mode="wide"))
b = INTRO
modes = ["full","mid","full","mid","full","mid"]
# different moments of the walk = different angle/pose: approach, close front pose, turn/side, walking away
PHASES = [0.52, 0.68, 0.80, 0.60, 0.88, 0.45]
k = 0
for it in items:
    n = it["src"]; tr = interp(info[n]["tr"])
    if it["kind"] == "A":
        D = info[n]["dur"]; ph = PHASES[k % len(PHASES)]
        if it["beats"] == 4:
            st = D*0.55
            shots.append(dict(kind="A", src=n, st=st, b0=b, b1=b+2, speed=1.0, mode="full"))
            shots.append(dict(kind="A", src=n, st=D*0.78, b0=b+2, b1=b+4, speed=1.0, mode="mid", trans="bump"))
        else:
            st = D*ph
            shots.append(dict(kind="A", src=n, st=st+0.2, b0=b, b1=b+2, speed=1.0, mode=modes[k % len(modes)]))
        k += 1
    else:
        shots.append(dict(kind="B", src=n, st=it["bst"]+0.15, b0=b, b1=b+4, speed=0.5, mode="full"))
    b += it["beats"]
assert b <= TOTAL - OUTRO, b
shots.append(dict(kind="outro", src="IMG_2482", st=7.0, b0=b, b1=TOTAL, speed=1.0, mode="wide"))
cyc = ["whip","zoom","glitch","whipv","spin","flash","whip","zoom","bump","glitch"]
for i, s in enumerate(shots):
    s["f0"] = bf(s["b0"]); s["f1"] = bf(s["b1"])
    if "trans" not in s: s["trans"] = cyc[i % len(cyc)]
    if s["b0"] in (8, 16, 64, 128) or s["kind"] == "outro": s["trans"] = "flash"
    if i == 0: s["trans"] = "none"
json.dump(shots, open(f"{S}/edl.json","w"), indent=1)
print(len(shots), "shots; contestants:", nA, "B:", [x[1] for x in Bsel], "hero:", sorted(hero), file=sys.stderr)
