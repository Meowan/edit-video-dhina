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
title=(f"fade=in:0:12,drawtext=fontfile={F}:text='RATU CANTIK ORANG ASLI':fontsize=78:fontcolor=white:borderw=5:bordercolor=0x5a1a6e:x=(w-tw)/2:y=h*0.16:"
 "alpha='if(lt(t,0.4),0,if(lt(t,1),(t-0.4)/0.6,if(lt(t,4.4),1,if(lt(t,5),(5-t)/0.6,0))))',"
 f"drawtext=fontfile={F}:text='Karnival Pesona Wanita  |  DUN Dong':fontsize=46:fontcolor=0xffe066:borderw=4:bordercolor=black:x=(w-tw)/2:y=h*0.16+105:"
 "alpha='if(lt(t,0.8),0,if(lt(t,1.4),(t-0.8)/0.6,if(lt(t,4.4),1,if(lt(t,5),(5-t)/0.6,0))))'")
fc.append(f"{vin}{title}[vout]")
fc.append(f"{ain}loudnorm=I=-16:TP=-1.5[aout]")
cmd=["ffmpeg","-nostdin","-v","error","-y"]
for f in segs: cmd+=["-i",f]
cmd+=["-filter_complex",";".join(fc),"-map","[vout]","-map","[aout]","-c:v","libx264","-preset","medium","-crf","24","-maxrate","7M","-bufsize","14M","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","192k","-movflags","+faststart",out]
subprocess.run(cmd,check=True)
print(dur(out))
