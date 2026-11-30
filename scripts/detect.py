import sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import read_frames
from ultralytics import YOLO
m = YOLO(sys.argv[1]); out = sys.argv[2]
for p in sys.argv[3:]:
    name = os.path.basename(p)[:-4]; of = f"{out}/{name}.json"
    if os.path.exists(of): continue
    fr = read_frames(p, 0, 999, 5, 360, 640)
    res = []
    for i in range(0, len(fr), 16):
        for r in m.predict(list(fr[i:i+16]), classes=[0], conf=0.25, imgsz=480, verbose=False):
            b = r.boxes; res.append([[*map(float, xy), float(c)] for xy, c in zip((b.xyxyn.numpy()), b.conf.numpy())])
    json.dump({"fps":5, "boxes":res}, open(of,"w")); print(name, len(res), flush=True)
