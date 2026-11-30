import json, os, sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from common import read_frames
from track import track, interp
S, OUT = sys.argv[1], sys.argv[2]
LIMIT = int(sys.argv[3]) if len(sys.argv) > 3 else None   # optional frame limit for previews
W, H, FPS, P = 1080, 1920, 30, 4
BEATF = 60/128*FPS
shots = json.load(open(f"{S}/edl.json"))
TOT = shots[-1]["f1"] if LIMIT is None else min(LIMIT, shots[-1]["f1"])
rng = np.random.default_rng(3)
def smooth(tr, sig=2.0):
    k = np.exp(-0.5*(np.arange(-6,7)/sig)**2); k /= k.sum()
    out = tr.copy()
    for c in range(tr.shape[1]):
        x = np.pad(tr[:,c], 6, mode="edge"); out[:,c] = np.convolve(x, k, "valid")
    return out
# ---------- per shot source + camera ----------
class Shot:
    def __init__(s, d):
        s.d = d; s.f0, s.f1 = d["f0"], d["f1"]
        p = f"{S}/src/{d['src']}.MOV"
        rfps = FPS / d["speed"]
        s.fa = s.f0 - P; s.fb = s.f1 + P
        ss = max(0.0, d["st"] - P*d["speed"]/FPS)
        s.ss = ss
        s.frames = read_frames(p, ss, (s.fb - s.fa + 2)/rfps, rfps, W, H)
        tr = interp(track(f"{S}/det/{d['src']}.json"))
        s.tr = smooth(tr) if not np.isnan(tr).all() else None
        s.rfps = rfps
        # shot-level zoom
        if d["mode"] == "wide" or s.tr is None:
            s.z0 = 1.0 if d["kind"] != "outro" else 1.05
        else:
            i0 = int(ss*5); i1 = int((ss + (s.fb-s.fa)/rfps)*5)+1
            hh = np.nanmedian(s.tr[i0:i1, 2])
            tgt = 0.86 if d["mode"] == "full" else 1.25
            zmax = 1.75 if d["kind"] == "A" else 2.3
            s.z0 = float(np.clip(tgt/max(hh,1e-3), 1.0, zmax))
    def img(s, f):
        i = int(np.clip(f - s.fa, 0, len(s.frames)-1)); return s.frames[i]
    def cam(s, f):
        """returns (cx, cy, zoom) in normalized source coords"""
        prog = (f - s.f0) / max(1, s.f1 - s.f0)
        z = s.z0 * (1 + 0.06*np.clip(prog, 0, 1))
        if s.d["mode"] == "wide":
            return 0.5, 0.5 - 0.03*prog, z * (1 + 0.08*np.clip(prog,0,1))
        if s.tr is None: return 0.5, 0.5, z
        t = s.ss + (f - s.fa) / s.rfps
        x = np.clip(t*5, 0, len(s.tr)-1); i = int(x); j = min(i+1, len(s.tr)-1); a = x - i
        cx, cy, h, top, bot = (1-a)*s.tr[i] + a*s.tr[j]
        if s.d["mode"] == "mid": cy = top + 0.42*h
        return cx, cy, z
    def render(s, f, ex_s=1.0, ex_dx=0.0, ex_dy=0.0, ex_rot=0.0):
        cx, cy, z = s.cam(f); z *= ex_s
        # beat pulse
        bp = (f / BEATF) % 1.0
        z *= 1 + 0.025*np.exp(-bp*6)
        hw, hh = 0.5/z, 0.5/z
        if ex_rot == 0: cx = np.clip(cx, hw, 1-hw); cy = np.clip(cy, hh, 1-hh)
        # affine: output pixel -> source pixel
        M = cv2.getRotationMatrix2D((W/2, H/2), ex_rot, 1/z)
        M[0,2] += cx*W - W/2 - ex_dx/z
        M[1,2] += cy*H - H/2 - ex_dy/z
        return cv2.warpAffine(s.img(f), M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
def ease(x): return x*x*(3-2*x)
def hblur(im, k, vertical=False):
    k = int(k)
    if k < 3: return im
    return cv2.blur(im, (1, k) if vertical else (k, 1))
def zoomblur(sh, f, base, amt):
    acc = np.zeros((H, W, 3), np.float32)
    for q in range(4): acc += sh.render(f, ex_s=base*(1+amt*q/3))
    return (acc/4).astype(np.uint8)
def glitch(im, strength):
    out = im.copy(); o = int(40*strength)
    out[:,:,0] = np.roll(im[:,:,0], o, 1); out[:,:,2] = np.roll(im[:,:,2], -o, 1)
    for _ in range(int(8*strength)+1):
        y = rng.integers(0, H-120); hgt = rng.integers(20, 160); dx = int(rng.integers(-150,150)*strength)
        out[y:y+hgt] = np.roll(out[y:y+hgt], dx, 1)
    return out
def transition(kind, a, b, f, cut):
    p = (f - (cut - P) + 0.5) / (2*P)          # 0..1
    if kind == "none": return b.render(f) if f >= cut else a.render(f)
    if kind == "whip" or kind == "whipv":
        v = kind == "whipv"; L = H if v else W; bl = 1 + 260*np.sin(np.pi*p)
        if p < 0.5:
            d = -ease(p*2)*L*0.6; im = a.render(f, ex_dx=0 if v else d, ex_dy=d if v else 0)
        else:
            d = (1-ease((p-0.5)*2))*L*0.6; im = b.render(f, ex_dx=0 if v else d, ex_dy=d if v else 0)
        return hblur(im, bl, v)
    if kind == "zoom":
        if p < 0.5: return zoomblur(a, f, 1 + 0.8*ease(p*2)**2, 0.25*np.sin(np.pi*p))
        return zoomblur(b, f, 1 + 0.5*(1-ease((p-0.5)*2)), 0.25*np.sin(np.pi*p))
    if kind == "spin":
        ang = 28*np.sin(np.pi*p) * (1 if p < 0.5 else -1)
        sh = a if p < 0.5 else b
        im = sh.render(f, ex_s=1 + 0.35*np.sin(np.pi*p), ex_rot=ang)
        return cv2.GaussianBlur(im, (0,0), 1 + 10*np.sin(np.pi*p))
    if kind == "flash":
        im = a.render(f) if f < cut else b.render(f, ex_s=1 + 0.15*max(0, 1-(f-cut)/P))
        al = max(0.0, 1 - abs(p-0.5)*2.6)
        return cv2.addWeighted(im, 1-al, np.full_like(im, 255), al, 0)
    if kind == "glitch":
        im = a.render(f) if f < cut else b.render(f)
        return glitch(im, np.sin(np.pi*p))
    if kind == "bump":
        if f < cut: return a.render(f)
        return b.render(f, ex_s=1 + 0.18*(1-ease(min(1,(f-cut)/P))))
    raise ValueError(kind)
# ---------- grading ----------
lut = np.clip(255*(0.5 + 1.12*(np.arange(256)/255 - 0.5) + 0.0), 0, 255).astype(np.uint8)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.32*(((xx-W/2)/(W*0.75))**2 + ((yy-H/2)/(H*0.75))**2)
vig = np.clip(vig, 0, 1)[..., None].astype(np.float32)
def grade(im):
    im = cv2.LUT(im, lut)
    g = cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
    im = cv2.addWeighted(im, 1.18, g, -0.18, 0)
    return (im.astype(np.float32)*vig).astype(np.uint8)
# ---------- titles ----------
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
def text_layer(lines):
    img = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(img)
    for txt, size, y, col, font, sp in lines:
        fnt = ImageFont.truetype(font, size)
        tw = d.textlength(txt, font=fnt) + sp*(len(txt)-1); x = (W - tw)/2
        for ch in txt:
            d.text((x, y), ch, font=fnt, fill=col); x += d.textlength(ch, font=fnt) + sp
    sh = Image.new("RGBA", (W, H), (0,0,0,0)); sh.putalpha(img.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v*0.85)))
    out = Image.alpha_composite(sh, img)
    return np.asarray(out).astype(np.float32)/255
GOLD = (247, 214, 122, 255)
TITLE = text_layer([("RATU", 190, 700, GOLD, FB, 18), ("KEBAYA", 190, 900, GOLD, FB, 14),
                    ("KARNIVAL PESONA WANITA · DUN DONG", 34, 1130, (255,255,255,255), FS, 3)])
END = text_layer([("RATU", 170, 720, GOLD, FB, 16), ("KEBAYA", 170, 900, GOLD, FB, 12),
                  ("TAHNIAH SEMUA PESERTA", 44, 1110, (255,255,255,255), FS, 5)])
def overlay(im, layer, f, f0, f1):
    t = f - f0
    if t < 0 or f >= f1: return im
    a_in = ease(min(1, t/10)); a_out = ease(min(1, (f1 - f)/8)) if f1 - f < 8 else 1
    al = a_in*a_out
    sc = 1.25 - 0.25*ease(min(1, t/10))
    lay = layer if abs(sc-1) < 1e-3 else cv2.warpAffine(layer, cv2.getRotationMatrix2D((W/2,H/2), 0, sc), (W,H))
    a = lay[..., 3:4]*al
    return (im.astype(np.float32)*(1-a) + lay[..., :3]*255*a).astype(np.uint8)
# ---------- main loop ----------
enc = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-i", f"{S}/music.wav", "-map","0:v","-map","1:a","-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p",
    "-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart", OUT], stdin=subprocess.PIPE)
cur = None; nxt = None; idx = 0
cache = {}
def get(i):
    if i not in cache:
        cache[i] = Shot(shots[i])
        for k in list(cache):
            if k < i - 1: del cache[k]
    return cache[i]
for f in range(TOT):
    while idx + 1 < len(shots) and f >= shots[idx+1]["f0"] + P: idx += 1
    sh = get(idx)
    if idx + 1 < len(shots) and f >= shots[idx+1]["f0"] - P:
        im = transition(shots[idx+1]["trans"], sh, get(idx+1), f, shots[idx+1]["f0"])
    elif idx > 0 and f < shots[idx]["f0"] + P:
        im = transition(shots[idx]["trans"], get(idx-1), sh, f, shots[idx]["f0"])
    else:
        im = sh.render(f)
    im = grade(im)
    im = overlay(im, TITLE, f, 6, shots[1]["f0"] - 2)
    im = overlay(im, END, f, shots[-1]["f0"] + 4, shots[-1]["f1"] + 100)
    if f >= shots[-1]["f1"] - 12:   # fade out to black
        im = (im.astype(np.float32) * max(0, (shots[-1]["f1"] - f)/12)).astype(np.uint8)
    enc.stdin.write(im.tobytes())
    if f % 150 == 0: print("frame", f, "/", TOT, flush=True)
enc.stdin.close(); enc.wait(); print("done", OUT)
