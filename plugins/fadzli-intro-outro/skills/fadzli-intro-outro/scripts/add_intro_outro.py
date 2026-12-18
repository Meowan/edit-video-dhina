#!/usr/bin/env python3
"""Insert the Fadzli Kamal cartoon card after the hook (intro) and at the end (outro).

Structure (from the client's reference video "ref1"):
    [hook 3-6 s] -> [cartoon intro 2.75 s + whoosh] -> [content] -> [cartoon outro + whoosh]

Usage:
    python3 add_intro_outro.py --input in.mp4 --output out.mp4 --hook-end 5.5
    python3 add_intro_outro.py --input in.mp4 --output out.mp4 --no-intro      # outro only
    python3 add_intro_outro.py --input in.mp4 --output out.mp4 --hook-end 0    # intro at the very start

Needs ffmpeg + ffprobe on PATH. Python stdlib only.
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
CARTOON = os.path.join(ASSETS, "cartoon_1080x1920.mp4")
WHOOSH = os.path.join(ASSETS, "whoosh.wav")
IMPACT = os.path.join(ASSETS, "impact.wav")
CARTOON_LEN = 2.75


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                   "format=duration:stream=codec_type,width,height,r_frame_rate",
                                   "-of", "json", path]).decode()
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1) if float(num) else 30.0
    has_audio = any(s["codec_type"] == "audio" for s in d["streams"])
    return int(v["width"]), int(v["height"]), fps, float(d["format"]["duration"]), has_audio


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--hook-end", type=float, default=5.0, help="seconds into the input where the hook ends (intro goes here)")
    ap.add_argument("--no-intro", action="store_true")
    ap.add_argument("--no-outro", action="store_true")
    ap.add_argument("--outro-len", type=float, default=CARTOON_LEN, help="outro length, max 2.75")
    ap.add_argument("--sfx-volume", type=float, default=0.6)
    a = ap.parse_args()

    W, H, fps, dur, has_audio = probe(a.input)
    fps = round(fps, 3) or 30
    hook = max(0.0, min(a.hook_end, dur))
    olen = max(0.5, min(a.outro_len, CARTOON_LEN))

    inputs = ["-i", a.input, "-i", CARTOON, "-i", WHOOSH, "-i", IMPACT]
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={fps},format=yuv420p"

    def cfit(src, tag, length):
        """Cartoon is 9:16. Portrait/square canvas: fill. Landscape: centred over a blurred copy."""
        if W <= H:
            f.append(f"{src}trim=0:{length},setpts=PTS-STARTPTS,{fit}[v{tag}]")
        else:
            f.append(f"{src}trim=0:{length},setpts=PTS-STARTPTS,fps={fps},split=2[bg{tag}][fg{tag}]")
            f.append(f"[bg{tag}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2[bb{tag}]")
            f.append(f"[fg{tag}]scale=-2:{H}[ff{tag}]")
            f.append(f"[bb{tag}][ff{tag}]overlay=(W-w)/2:0,setsar=1,format=yuv420p[v{tag}]")
    f, vlab, alab = [], [], []

    def main_part(tag, t0, t1):
        f.append(f"[0:v]trim={t0}:{t1},setpts=PTS-STARTPTS,{fit}[v{tag}]")
        if has_audio:
            f.append(f"[0:a]atrim={t0}:{t1},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo[a{tag}]")
        else:
            f.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{t1 - t0}[a{tag}]")
        vlab.append(f"[v{tag}]"); alab.append(f"[a{tag}]")

    def cartoon(tag, length):
        cfit("[1:v]", tag, length)
        f.append(f"[2:a]volume={a.sfx_volume},aformat=sample_rates=48000:channel_layouts=stereo[w{tag}]")
        f.append(f"[3:a]volume={a.sfx_volume * 0.8},aformat=sample_rates=48000:channel_layouts=stereo,adelay=120|120[i{tag}]")
        f.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{length}[s{tag}]")
        f.append(f"[s{tag}][w{tag}][i{tag}]amix=inputs=3:duration=first:normalize=0,afade=t=out:st={length - 0.3}:d=0.3[a{tag}]")
        vlab.append(f"[v{tag}]"); alab.append(f"[a{tag}]")

    # the SFX inputs are used once per cartoon: split them when both intro and outro run
    n_cart = (0 if a.no_intro else 1) + (0 if a.no_outro else 1)
    if n_cart == 2:
        f.append("[2:a]asplit=2[wa][wb]"); f.append("[3:a]asplit=2[ia][ib]"); f.append("[1:v]split=2[ca][cb]")

    def cartoon_split(tag, length, w, i, c):
        cfit(c, tag, length)
        f.append(f"{w}volume={a.sfx_volume},aformat=sample_rates=48000:channel_layouts=stereo[w{tag}]")
        f.append(f"{i}volume={a.sfx_volume * 0.8},aformat=sample_rates=48000:channel_layouts=stereo,adelay=120|120[i{tag}]")
        f.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{length}[s{tag}]")
        f.append(f"[s{tag}][w{tag}][i{tag}]amix=inputs=3:duration=first:normalize=0,afade=t=out:st={length - 0.3}:d=0.3[a{tag}]")
        vlab.append(f"[v{tag}]"); alab.append(f"[a{tag}]")

    if a.no_intro:
        main_part("m", 0, dur)
    else:
        if hook > 0.05:
            main_part("h", 0, hook)
        if n_cart == 2:
            cartoon_split("ci", CARTOON_LEN, "[wa]", "[ia]", "[ca]")
        else:
            cartoon("ci", CARTOON_LEN)
        main_part("m", hook, dur)
    if not a.no_outro:
        if n_cart == 2:
            cartoon_split("co", olen, "[wb]", "[ib]", "[cb]")
        else:
            cartoon("co", olen)

    n = len(vlab)
    f.append("".join(v + x for v, x in zip(vlab, alab)) + f"concat=n={n}:v=1:a=1[vout][aout]")
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(f),
           "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.output]
    subprocess.run(cmd, check=True)
    total = dur + (0 if a.no_intro else CARTOON_LEN) + (0 if a.no_outro else olen)
    print(f"wrote {a.output}  ({total:.2f}s: hook {0 if a.no_intro else hook:.2f}s"
          f"{'' if a.no_intro else ' + intro 2.75s'} + content{'' if a.no_outro else f' + outro {olen:.2f}s'})")


if __name__ == "__main__":
    sys.exit(main())
