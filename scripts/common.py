import subprocess, numpy as np
HDR = "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
def is_hdr(path):
    o = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=color_transfer","-of","csv=p=0",path],capture_output=True,text=True).stdout
    return "b67" in o or "2084" in o
def read_frames(path, ss, dur, fps, w, h):
    vf = (HDR+"," if is_hdr(path) else "") + f"fps={fps},scale={w}:{h}:flags=bicubic,format=rgb24"
    cmd = ["ffmpeg","-v","error","-ss",str(ss),"-t",str(dur),"-i",path,"-vf",vf,"-f","rawvideo","-"]
    raw = subprocess.run(cmd,capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,h,w,3)
