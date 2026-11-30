import subprocess, sys
S=sys.argv[1]; out=sys.argv[2]
F="/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
segs=[f"{S}/seg/{i:02d}.mp4" for i in range(32)]  # drop seg 32 (clip before outro)
segs.append(f"{S}/outro.mp4")
dur=lambda f: float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
D=[dur(f) for f in segs]
T=0.35
tr=["zoomin","slideleft","hblur","smoothup","circleopen","slideright","fadewhite","smoothleft","radial","coverup","squeezev","slidedown","wipetl","fadewhite"]
fc=[];vin="[0:v]";ain="[0:a]";off=0
for i in range(1,len(segs)):
    off+=D[i-1]-T
    t="fadewhite" if i==len(segs)-1 else tr[(i-1)%len(tr)]
    fc.append(f"{vin}[{i}:v]xfade=transition={t}:duration={T}:offset={off:.3f}[v{i}]")
    fc.append(f"{ain}[{i}:a]acrossfade=d={T}[a{i}]")
    vin=f"[v{i}]";ain=f"[a{i}]"
title="fade=in:0:12"
fc.append(f"{vin}{title}[vout]")
fc.append(f"{ain}loudnorm=I=-16:TP=-1.5[aout]")
cmd=["ffmpeg","-nostdin","-v","error","-y"]
for f in segs: cmd+=["-i",f]
cmd+=["-filter_complex",";".join(fc),"-map","[vout]","-map","[aout]","-c:v","libx264","-preset","medium","-crf","24","-maxrate","7M","-bufsize","14M","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","192k","-movflags","+faststart",out]
subprocess.run(cmd,check=True)
print(dur(out))
