import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import read_frames
model, out = sys.argv[1], sys.argv[2]
W, H = 720, 1280
det = cv2.FaceDetectorYN.create(model, "", (W, H), 0.6, 0.3, 5000)
for p in sys.argv[3:]:
    name = os.path.basename(p)[:-4]; of = f"{out}/{name}.json"
    if os.path.exists(of): continue
    res = []
    for fr in read_frames(p, 0, 999, 4, W, H):
        _, f = det.detect(cv2.cvtColor(fr, cv2.COLOR_RGB2BGR))
        res.append([] if f is None else [[float(v) for v in r[:15]] for r in f])
    json.dump({"fps": 4, "W": W, "H": H, "faces": res}, open(of, "w")); print(name, len(res), flush=True)
