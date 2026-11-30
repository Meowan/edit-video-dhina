import json, numpy as np
import os
def track(detfile):
    if not os.path.exists(detfile): return np.full((2,5), np.nan)
    d = json.load(open(detfile)); fr = d["boxes"]; n = len(fr)
    out = np.full((n, 5), np.nan)  # cx, cy, h, top, bottom
    def score(b):
        x1,y1,x2,y2,c = b; h=y2-y1; cx=(x1+x2)/2
        s = h * np.exp(-((cx-0.5)/0.25)**2) * (0.5+c)
        if y1 > 0.55: s *= 0.2           # foreground audience heads
        if x2-x1 > 0.9*h: s *= 0.4       # wide boxes = seated / groups
        return s
    prev = None
    # seed: best global box
    best = max(((score(b), i, b) for i, f in enumerate(fr) for b in f), default=None)
    if best is None: return out
    order = list(range(best[1], n)) + list(range(best[1]-1, -1, -1))
    seeds = {}
    for i in order:
        if i == best[1]-1: prev = seeds[best[1]]
        cands = fr[i]
        if not cands: prev=None if prev is None else prev; continue
        def s2(b):
            s = score(b)
            if prev is not None:
                pcx=(prev[0]+prev[2])/2; pcy=(prev[1]+prev[3])/2; ph=prev[3]-prev[1]
                cx=(b[0]+b[2])/2; cy=(b[1]+b[3])/2
                dist = np.hypot(cx-pcx, (cy-pcy))/max(ph,0.05)
                s *= np.exp(-dist*1.5) * np.exp(-abs(np.log(max(b[3]-b[1],1e-3)/max(ph,1e-3))))
            return s
        b = max(cands, key=s2)
        if s2(b) < 0.01: continue
        seeds[i] = b; prev = b
        x1,y1,x2,y2,c = b
        out[i] = [(x1+x2)/2, (y1+y2)/2, y2-y1, y1, y2]
    return out
def interp(tr):
    t = np.arange(len(tr)); res = tr.copy()
    for k in range(tr.shape[1]):
        ok = ~np.isnan(tr[:,k])
        if ok.sum() >= 2: res[:,k] = np.interp(t, t[ok], tr[ok,k])
    return res
