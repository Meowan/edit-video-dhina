import sys, json, subprocess, numpy as np, torch
sys.path.insert(0, sys.argv[1]+"/scripts"); import plan
from transformers import AutoImageProcessor, AutoModelForObjectDetection
from PIL import Image
S=sys.argv[1]; torch.set_num_threads(4)
proc=AutoImageProcessor.from_pretrained(S+"/yolos"); model=AutoModelForObjectDetection.from_pretrained(S+"/yolos").eval()
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
out={}
for clip,st in plan.PANELS:
    f=f"{S}/src/IMG_{clip}.MOV"; d=dur(f); L=min(plan.TD,d); st=min(st,max(0,d-L))
    raw=subprocess.run(["ffmpeg","-nostdin","-v","error","-ss",str(st),"-t",str(L),"-i",f,"-vf","fps=4,scale=270:480","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    fr=np.frombuffer(raw,np.uint8).reshape(-1,480,270,3)
    pts=[]; prev=None
    for i,im in enumerate(fr):
        with torch.no_grad():
            o=model(**proc(images=Image.fromarray(im),return_tensors="pt"))
        r=proc.post_process_object_detection(o,threshold=0.6,target_sizes=[(480,270)])[0]
        bx=[(b.tolist()) for b,l in zip(r["boxes"],r["labels"]) if model.config.id2label[l.item()]=="person"]
        if not bx: continue
        bx.sort(key=lambda b:-(b[2]-b[0])*(b[3]-b[1])); cand=bx[:3]
        if prev is None: b=cand[0]
        else: b=min(cand,key=lambda b:abs((b[0]+b[2])/2/270-prev)-((b[2]-b[0])*(b[3]-b[1]))/(270*480))
        cx=(b[0]+b[2])/2/270; prev=cx; pts.append((i/4,round(cx,3)))
    out[clip]={"start":st,"len":L,"dur":d,"pts":pts}
    print(clip,st,L,[p[1] for p in pts],flush=True)
json.dump(out,open(S+"/detect.json","w"),indent=1)
