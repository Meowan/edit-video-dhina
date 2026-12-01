# Full-screen single clips, every participant, energetic transitions between each clip
import sys, subprocess
S=sys.argv[1]; OUT=sys.argv[2]; SC=f"{S}/seg3"; subprocess.run(["mkdir","-p",SC])
CUTS=[("2360",0.5,2.6),("2362",3.0,2.8),  # opening: banner + stage
 ("2363",0.0,2.5),("2365",0.3,2.4),("2367",1.5,2.5),("2370",0.6,2.5),("2372",2.0,2.4),("2374",0.3,2.2),
 ("2375",0.5,2.4),("2377",3.4,2.5),("2378",3.0,2.0),("2380",1.5,2.5),("2382",1.0,2.4),("2383",1.5,2.2),
 ("2384",2.0,2.4),("2386",0.8,2.2),("2387",2.0,2.5),("2388",1.0,2.4),("2390",1.5,2.5),("2391",3.0,2.4),
 ("2393",3.0,2.4),("2394",6.0,2.5),("2395",2.0,2.4),("2396",4.0,2.5),("2397",3.0,2.6),("2398",5.0,2.4),
 ("2399",3.0,2.6),("2400",4.5,2.4),("2401",4.5,2.4),("2402",6.0,2.5),("2403",8.0,3.0),("2405",3.0,2.5),
 ("2406",8.0,3.0),("2407",7.0,3.0),
 ("2389",0.4,2.5),("2404",0.0,2.6)]  # closing: stage line-up + crowd
def run(c): subprocess.run(["ffmpeg","-nostdin","-v","error","-y"]+c,check=True)
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
segs=[]
for i,(c,st,L) in enumerate(CUTS):
    o=f"{SC}/{i:02d}.mp4"
    run(["-ss",str(st),"-t",str(L),"-i",f"{S}/src/IMG_{c}.MOV","-vf","scale=1080:1920,fps=30,setsar=1,eq=saturation=1.15:contrast=1.04",
         "-af","aresample=48000","-ac","2","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",o])
    segs.append(o)
segs.append(f"{S}/outro.mp4")
D=[dur(f) for f in segs]; T=0.35
tr=["zoomin","slideleft","hblur","smoothup","circleopen","slideright","fadewhite","smoothleft","radial","coverup","squeezev","slidedown","wipetl","fadewhite"]
fc=[];vin="[0:v]";ain="[0:a]";off=0
for i in range(1,len(segs)):
    off+=D[i-1]-T; t="fadewhite" if i==len(segs)-1 else tr[(i-1)%len(tr)]
    fc.append(f"{vin}[{i}:v]xfade=transition={t}:duration={T}:offset={off:.3f}[v{i}]")
    fc.append(f"{ain}[{i}:a]acrossfade=d={T}[a{i}]"); vin=f"[v{i}]";ain=f"[a{i}]"
fc.append(f"{vin}fade=in:0:10[vout]"); fc.append(f"{ain}loudnorm=I=-16:TP=-1.5[aout]")
args=[]
for f in segs: args+=["-i",f]
run(args+["-filter_complex",";".join(fc),"-map","[vout]","-map","[aout]","-c:v","libx264","-preset","medium","-crf","24","-maxrate","7M","-bufsize","14M","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT])
print("participants",len(CUTS)-4,"final",dur(OUT))
