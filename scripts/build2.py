# Varied presentation styles per participant group
import sys, json, subprocess, statistics
S=sys.argv[1]; OUT=sys.argv[2]
SRC=f"{S}/src"; SC=f"{S}/scenes2"; subprocess.run(["mkdir","-p",SC])
det=json.load(open(S+"/detect.json"))
ENC=["-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-ar","48000","-ac","2"]
LOOK="eq=saturation=1.15:contrast=1.04"
def run(c): subprocess.run(["ffmpeg","-nostdin","-v","error","-y"]+c,check=True)
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
def src(c): return f"{SRC}/IMG_{c}.MOV"
def inp(c,st,L): return ["-ss",str(st),"-t",str(L),"-i",src(c)]
def outv(o,fc,v="[v]",a="[a]",L=None):
    run(fc[0]+["-filter_complex",";".join(fc[1]),"-map",v,"-map",a]+(["-t",str(L)] if L else [])+ENC+[o]); return o
AUD=lambda k,L:f"[{k}:a]aresample=48000,apad,atrim=0:{L}[a]"
BG=lambda lab,L:f"{lab}scale=1080:1920,fps=30,tpad=stop_mode=clone:stop_duration={L},boxblur=30:2,eq=brightness=-0.15:saturation=1.3,setsar=1"
def concat(name,files):
    lst=f"{SC}/{name}.txt"; open(lst,"w").write("".join(f"file '{f}'\n" for f in files))
    o=f"{SC}/{name}.mp4"; run(["-f","concat","-safe","0","-i",lst,"-c","copy",o]); return o
def single(name,c,st,L):
    return outv(f"{SC}/{name}.mp4",(inp(c,st,L),[f"[0:v]scale=1080:1920,fps=30,setsar=1,{LOOK}[v]",AUD(0,L)]))
def xexpr(c,CW):
    i=det[c]; pts=i.get("force") or i["pts"] or [(0,0.5)]
    xs=[p[1] for p in pts]; sm=[statistics.median(xs[max(0,k-2):k+3]) for k in range(len(xs))]
    px=[(p[0],max(0,min(1080-CW,v*1080-CW/2))) for p,v in zip(pts,sm)]
    e=f"{px[-1][1]:.0f}"
    for (t0,x0),(t1,x1) in reversed(list(zip(px,px[1:]))):
        e=f"if(lt(t,{t1:.2f}),{x0:.0f}+({x1:.0f}-{x0:.0f})*(t-{t0:.2f})/{max(t1-t0,0.01):.2f},{e})"
    return f"if(lt(t,{px[0][0]:.2f}),{px[0][1]:.0f},{e})"
FLASH=lambda L,at,d: f"color=white:s=1080x1920:r=30:d={L},format=rgba,fade=t=in:st={max(0,at-0.06)}:d=0.06:alpha=1,fade=t=out:st={at}:d={d}:alpha=1[fl]"
# --- styles ---
def freeze(name,c,st,play=1.4,hold=0.8):
    L=play+hold; Z=f"if(lt(t,{play}),1,1+0.09*min(1,(t-{play})/{hold}))"
    return outv(f"{SC}/{name}.mp4",(inp(c,st,play)+inp(c,st,L),[
      f"[0:v]fps=30,tpad=stop_mode=clone:stop_duration={hold},scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame,crop=1080:1920,setsar=1,{LOOK}[b]",
      FLASH(L,play,0.35),"[b][fl]overlay=0:0:shortest=1[v]",AUD(1,L)]),L=L)
def ramp(name,c,st,fast=2.0,slow=0.7):
    L=fast/2+slow*2
    return outv(f"{SC}/{name}.mp4",(inp(c,st,fast+slow)+inp(c,st,L),[
      f"[0:v]split[x][y];[x]trim=0:{fast},setpts=(PTS-STARTPTS)/2[f];[y]trim={fast}:{fast+slow},setpts=(PTS-STARTPTS)*2[s];[f][s]concat=n=2:v=1:a=0,fps=30,scale=1080:1920,setsar=1,{LOOK}[v]",
      AUD(1,L)]),L=L)
def duo(name,a,b,L=4.0):
    ia,ib=det[a],det[b]
    return outv(f"{SC}/{name}.mp4",(inp(a,ia["start"],L)+inp(b,ib["start"],L),[
      f"[0:v]split[a0][bga]",
      f"[a0]crop=540:1920:x='{xexpr(a,540)}':y=0,fps=30,tpad=stop_mode=clone:stop_duration={L},{LOOK},setsar=1[pa]",
      f"[1:v]crop=540:1920:x='{xexpr(b,540)}':y=0,fps=30,tpad=stop_mode=clone:stop_duration={L},{LOOK},setsar=1[pb]",
      BG("[bga]",L)+"[bg]",
      "[bg][pa]overlay=x='-540*max(0,1-t/0.3)':y=0:eval=frame[o1]",
      "[o1][pb]overlay=x='540+540*max(0,1-(t-0.12)/0.3)':y=0:eval=frame,drawbox=x=536:y=0:w=8:h=1920:color=white@0.95:t=fill,trim=0:"+str(L)+"[v]",
      f"[0:a]aresample=48000,apad,volume=0.7[x0];[1:a]aresample=48000,apad,volume=0.7[x1];[x0][x1]amix=inputs=2:normalize=0,atrim=0:{L}[a]"]),L=L)
def polaroid(name,c,st,ang,dirn,L=2.3):
    return outv(f"{SC}/{name}.mp4",(inp(c,st,L),[
      "[0:v]split[p][q]",BG("[q]",L)+"[bg]",
      f"[p]fps=30,scale=820:1458,{LOOK},pad=868:1580:24:24:white,format=rgba,rotate={ang}*PI/180:c=none:ow=rotw({ang}*PI/180):oh=roth({ang}*PI/180)[card]",
      f"[bg][card]overlay=x='(W-w)/2+{dirn}*1300*max(0,1-t/0.3)':y='(H-h)/2-40':eval=frame,trim=0:{L}[v]",AUD(0,L)]),L=L)
def quad(name,clips,L=4.6):
    a=[];fc=[]
    for k,(c,st) in enumerate(clips):
        a+=inp(c,st,L)
    fc=[f"[0:v]split[c0][q]",BG("[q]",L)+"[bg]"]
    for k in range(4):
        lab="[c0]" if k==0 else f"[{k}:v]"
        fc.append(f"{lab}fps=30,scale=540:960,tpad=stop_mode=clone:stop_duration={L},{LOOK},setsar=1[c{k}s]")
    cur="[bg]"
    for k in range(4):
        x,y=(k%2)*540,(k//2)*960; d=0.18*k
        fc.append(f"{cur}[c{k}s]overlay=x={x}:y={y}:enable='gte(t,{d})'[o{k}]"); cur=f"[o{k}]"
    fc.append(f"{cur}drawbox=x=537:y=0:w=6:h=1920:color=white@0.95:t=fill,drawbox=x=0:y=957:w=1080:h=6:color=white@0.95:t=fill,trim=0:{L}[v]")
    fc.append(";".join(f"[{k}:a]aresample=48000,apad,volume=0.5[x{k}]" for k in range(4))+f";[x0][x1][x2][x3]amix=inputs=4:normalize=0,atrim=0:{L}[a]")
    return outv(f"{SC}/{name}.mp4",(a,fc),L=L)
def punch(name,c,st,L=2.4):
    Z="1.22-0.22*min(1,t/0.25)"
    return outv(f"{SC}/{name}.mp4",(inp(c,st,L),[
      f"[0:v]fps=30,scale=w='trunc(1080*({Z})/2)*2':h='trunc(1920*({Z})/2)*2':eval=frame,crop=1080:1920,setsar=1,{LOOK}[b]",
      FLASH(L,0.06,0.25),"[b][fl]overlay=0:0:shortest=1[v]",AUD(0,L)]),L=L)
def glitch(name,c,st,L=2.4,g=0.3):
    return outv(f"{SC}/{name}.mp4",(inp(c,st,L),[
      f"[0:v]fps=30,scale=1080:1920,setsar=1,{LOOK},split[x][y]",
      f"[x]trim=0:{g},setpts=PTS-STARTPTS,crop=1020:1813:x='30+28*sin(n*2.7)':y='53+28*cos(n*3.3)',scale=1080:1920,rgbashift=rh=-26:bh=26:gv=8,noise=alls=18:allf=t,setsar=1[gl]",
      f"[y]trim={g}:{L},setpts=PTS-STARTPTS[rest]",
      "[gl][rest]concat=n=2:v=1:a=0[v]",AUD(0,L)]),L=L)
# triptych from previous build (reuse rendered scene)
groups=[]
groups.append(concat("g_open",[single("o0","2360",0.5,3.0),single("o1","2362",3.0,3.0)]))
groups.append(single("g_hero1","2363",0.0,3.2))
groups.append(f"{S}/scenes/t00.mp4")  # 2365,2367,2370 three-panel (unchanged)
groups.append(concat("g_glitch",[glitch("f0","2372",0.8),glitch("f1","2374",0.0),glitch("f2","2375",1.0),glitch("f3","2377",2.2)])); print("glitch",flush=True)
groups.append(concat("g_duo",[duo("d0","2378","2380"),duo("d1","2382","2383")])); print("duo",flush=True)
groups.append(concat("g_ramp",[ramp("r0","2384",1.3),ramp("r1","2386",0.3),ramp("r2","2387",0.6),ramp("r3","2388",1.6)])); print("ramp",flush=True)
groups.append(concat("g_pol",[polaroid("p0","2390",1.5,-4,1),polaroid("p1","2391",1.0,4,-1),polaroid("p2","2393",3.0,-3,1)])); print("polaroid",flush=True)
groups.append(concat("g_quad",[quad("q0",[("2394",5.0),("2395",1.5),("2396",3.5),("2397",1.6)]),quad("q1",[("2398",4.5),("2399",2.0),("2400",3.5),("2401",4.0)])])); print("quad",flush=True)
groups.append(concat("g_punch",[punch("k0","2402",6.0),punch("k1","2403",8.0),punch("k2","2405",2.5),punch("k3","2406",7.5)])); print("punch",flush=True)
groups.append(single("g_hero2","2407",6.5,3.5))
groups.append(concat("g_close",[single("z0","2389",0.3,2.6),single("z1","2404",0.0,3.2)]))
groups.append(f"{S}/scenes/outro.mp4")
T=0.35; D=[dur(f) for f in groups]
tr=["zoomin","slideleft","hblur","smoothup","circleopen","slideright","radial","smoothleft","coverup","squeezev","slidedown","wipetl"]
fc=[];vin="[0:v]";ain="[0:a]";off=0
for i in range(1,len(groups)):
    off+=D[i-1]-T; t="fadewhite" if i==len(groups)-1 else tr[(i-1)%len(tr)]
    fc.append(f"{vin}[{i}:v]xfade=transition={t}:duration={T}:offset={off:.3f}[v{i}]")
    fc.append(f"{ain}[{i}:a]acrossfade=d={T}[a{i}]"); vin=f"[v{i}]";ain=f"[a{i}]"
fc.append(f"{vin}fade=in:0:10[vout]"); fc.append(f"{ain}loudnorm=I=-16:TP=-1.5[aout]")
args=[]
for f in groups: args+=["-i",f]
run(args+["-filter_complex",";".join(fc),"-map","[vout]","-map","[aout]","-c:v","libx264","-preset","medium","-crf","23","-maxrate","8M","-bufsize","16M","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT])
print("final",dur(OUT))
