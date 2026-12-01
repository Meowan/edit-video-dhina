import sys, json, subprocess
S=sys.argv[1]; OUT=sys.argv[2]
sys.path.insert(0,S+"/scripts"); import plan
TD=plan.TD; det=json.load(open(S+"/detect.json")); det["2365"]["force"]=[(0,0.48)]
SC=f"{S}/scenes"; subprocess.run(["mkdir","-p",SC])
ENC=["-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-ar","48000","-ac","2"]
LOOK="eq=saturation=1.15:contrast=1.04"
def run(c): subprocess.run(["ffmpeg","-nostdin","-v","error","-y"]+c,check=True)
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
def single(name,clip,st,L):
    o=f"{SC}/{name}.mp4"
    run(["-ss",str(st),"-t",str(L),"-i",f"{S}/src/IMG_{clip}.MOV","-vf",f"scale=1080:1920,fps=30,setsar=1,{LOOK}","-af","aresample=48000"]+ENC+[o]); return o
CW,PW,PH,GAP=500,352,1352,12
def xexpr(info):
    pts=info.get("force") or info["pts"] or [(0,0.5)]
    xs=[p[1] for p in pts]
    import statistics
    sm=[statistics.median(xs[max(0,i-2):i+3]) for i in range(len(xs))]  # median filter
    px=[(p[0],max(0,min(1080-CW,c*1080-CW/2))) for p,c in zip(pts,sm)]
    e=f"{px[-1][1]:.0f}"
    for (t0,x0),(t1,x1) in reversed(list(zip(px,px[1:]))):
        e=f"if(lt(t,{t1:.2f}),{x0:.0f}+({x1:.0f}-{x0:.0f})*(t-{t0:.2f})/{max(t1-t0,0.01):.2f},{e})"
    return f"if(lt(t,{px[0][0]:.2f}),{px[0][1]:.0f},{e})"
def trip(name,clips):
    o=f"{SC}/{name}.mp4"; args=[]; fc=[]
    for k,c in enumerate(clips):
        i=det[c]; f=TD/i["len"]
        args+=["-ss",str(i["start"]),"-t",str(i["len"]),"-i",f"{S}/src/IMG_{c}.MOV"]
        fc.append(f"[{k}:v]split[s{k}][b{k}]")
        fc.append(f"[s{k}]crop={CW}:1920:x='{xexpr(i)}':y=0,scale={PW}:{PH},setpts=(PTS-STARTPTS)*{f:.4f},fps=30,tpad=stop_mode=clone:stop_duration={TD},{LOOK},drawbox=0:0:iw:ih:white@0.9:t=5,setsar=1[p{k}]")
        fc.append(f"[{k}:a]aresample=48000,atempo={1/f:.4f},apad,volume=0.6[a{k}]")
        if k!=1: fc.append(f"[b{k}]nullsink")
    fc.append(f"[b1]scale=1080:1920,setpts=(PTS-STARTPTS)*{det[clips[1]] and TD/det[clips[1]]['len']:.4f},fps=30,tpad=stop_mode=clone:stop_duration={TD},boxblur=30:2,eq=brightness=-0.15:saturation=1.3,setsar=1[bg]")
    y0=(1920-PH)//2; cur="[bg]"
    for k in range(3):
        d=0.12*k; sgn="-" if k%2==0 else "+"
        fc.append(f"{cur}[p{k}]overlay=x={k*(PW+GAP)}:y='{y0}{sgn}1750*min(1,max(0,1-(t-{d})/0.3))':eval=frame[o{k}]"); cur=f"[o{k}]"
    fc.append(f"{cur}trim=0:{TD},setpts=PTS-STARTPTS[v]")
    fc.append(f"[a0][a1][a2]amix=inputs=3:normalize=0,atrim=0:{TD}[a]")
    run(args+["-filter_complex",";".join(fc),"-map","[v]","-map","[a]","-t",str(TD)]+ENC+[o]); return o
scenes=[]
for n,(c,st,L) in enumerate(plan.OPEN): scenes.append(single(f"a{n}",c,st,L))
scenes.append(single("h0",*plan.HERO_FIRST))
P=[c for c,_ in plan.PANELS]
for n in range(0,len(P),3): scenes.append(trip(f"t{n//3:02d}",P[n:n+3])); print("trip",n//3,flush=True)
scenes.append(single("h1",*plan.HERO_LAST))
for n,(c,st,L) in enumerate(plan.CLOSE): scenes.append(single(f"z{n}",c,st,L))
run(["-i","/root/.claude/uploads/c11b8f7d-4831-546c-9210-7c952fe8ba27/bcda5816-outro_YB.MOV","-vf","scale=1080:1920,fps=30,setsar=1","-af","aresample=48000"]+ENC+[f"{SC}/outro.mp4"])
scenes.append(f"{SC}/outro.mp4")
# join with energetic transitions
T=0.35; D=[dur(f) for f in scenes]
tr=["zoomin","slideleft","hblur","smoothup","circleopen","slideright","fadewhite","smoothleft","radial","coverup","squeezev","slidedown","wipetl"]
fc=[];vin="[0:v]";ain="[0:a]";off=0
for i in range(1,len(scenes)):
    off+=D[i-1]-T
    t="fadewhite" if i==len(scenes)-1 else tr[(i-1)%len(tr)]
    fc.append(f"{vin}[{i}:v]xfade=transition={t}:duration={T}:offset={off:.3f}[v{i}]")
    fc.append(f"{ain}[{i}:a]acrossfade=d={T}[a{i}]"); vin=f"[v{i}]";ain=f"[a{i}]"
fc.append(f"{vin}fade=in:0:10[vout]"); fc.append(f"{ain}loudnorm=I=-16:TP=-1.5[aout]")
args=[]
for f in scenes: args+=["-i",f]
run(args+["-filter_complex",";".join(fc),"-map","[vout]","-map","[aout]","-c:v","libx264","-preset","medium","-crf","23","-maxrate","8M","-bufsize","16M","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT])
print("final",dur(OUT))
