---
name: fadzli-intro-outro
description: Fadzli Kamal's branded cartoon intro/outro card (caricature with name + Facebook/TikTok/Instagram/Threads icons, @fadzlikamal06). Use whenever editing, cutting or rendering a video for Fadzli Kamal / "Dato'" (press conference clips, majlis, program rakyat, TikTok/Reels/Shorts), or when the user asks for "intro", "outro", "kartun", "cartoon", "branding", "macam ref1" or "intro outro aku". Puts the cartoon right AFTER the hook and again at the END, each with a whoosh + impact, following the ref1 reference structure. Works on any finished MP4 (ffmpeg script) or inside a HyperFrames composition.
---

# Fadzli Kamal intro / outro

The client's channel style (from his reference video "ref1"):

```
[HOOK 3–6 s]  ->  [CARTOON INTRO 2.75 s]  ->  [CONTENT]  ->  [CARTOON OUTRO 2.6–2.75 s]
  strong line      whoosh + impact              points       whoosh + impact, then end
```

- **Hook first, never the cartoon first.** Frame 0 must be the hook (Dato' on camera / a bold line / the key number). The cartoon only comes after the hook sentence finishes.
- The cartoon is the same clip for intro and outro. It already shows "FADZLI KAMAL", the social icons, a subscribe button and the TikTok @fadzlikamal06 watermark, so do **not** put captions, titles or chips over it.
- No speech plays over the cartoon. Pause the voice there; let the music swell (if there is music) and play the whoosh/impact.
- Total length rule the client uses: keep the whole video ≤ 90 s including both cartoon cards.

## Assets (in `assets/`)

| File | What |
| --- | --- |
| `cartoon_1080x1920.mp4` | 2.75 s, 1080×1920, 30 fps, silent. The intro/outro card. |
| `whoosh.wav` | 0.75 s whoosh, peaks ~0.5 s in. Start it 0.5 s before a cut so the peak lands on the cut. |
| `impact.wav` | Low boom + crack for the moment the card lands. |
| `preview.jpg` | Still of the card. |

All three are original/owned (the cartoon is the client's own branding; the SFX were synthesised), so they are safe to reuse.

## A. Finished MP4 → add intro + outro (fastest)

```bash
python3 <skill_dir>/scripts/add_intro_outro.py --input edit.mp4 --output final.mp4 --hook-end 5.5
```

- `--hook-end` = second in the input where the hook sentence has fully finished (check the transcript; cut in the pause after the last word, never mid-word). `0` puts the intro at the very start.
- `--no-intro` / `--no-outro` to add only one. `--outro-len 2.6` to shorten the outro. `--sfx-volume 0.6` default.
- Any aspect ratio: portrait/square fills the frame; landscape centres the card over a blurred copy.
- Needs `ffmpeg`/`ffprobe`. The input's own audio is kept for hook + content; the cards carry whoosh + impact only.
- After it runs, look at a few frames (hook, card, first content frame, outro) before handing the file over.

## B. Inside a HyperFrames composition

Copy the assets into the project (`assets/fx/cartoon.mp4`, `assets/sfx/whoosh.wav`, `assets/sfx/impact.wav`), then in `index.html`:

```html
<!-- intro: right after the hook line ends (HOOK_END), voice resumes at HOOK_END + 2.75 -->
<video id="intro" class="clip shot" src="assets/fx/cartoon.mp4" data-start="HOOK_END" data-duration="2.75" data-media-start="0" muted playsinline></video>
<audio id="wh-in"  class="clip" src="assets/sfx/whoosh.wav" data-start="HOOK_END-0.5" data-duration="0.75" data-volume="0.55"></audio>
<audio id="im-in"  class="clip" src="assets/sfx/impact.wav" data-start="HOOK_END"     data-duration="0.75" data-volume="0.35"></audio>
<!-- outro: after the last spoken word (OUTRO), the root data-duration = OUTRO + 2.6 -->
<video id="outro" class="clip shot" src="assets/fx/cartoon.mp4" data-start="OUTRO" data-duration="2.6" data-media-start="0" muted playsinline></video>
<audio id="wh-out" class="clip" src="assets/sfx/whoosh.wav" data-start="OUTRO-0.5" data-duration="0.75" data-volume="0.55"></audio>
<audio id="im-out" class="clip" src="assets/sfx/impact.wav" data-start="OUTRO"     data-duration="0.75" data-volume="0.4"></audio>
```

- Build the voice track with a gap of 2.75 s after the hook chunk so the speech pauses during the intro.
- Hide captions, chips and stat cards for `[HOOK_END, HOOK_END+2.75)` and from `OUTRO` on; give the music a volume-lane bump to ~0.9 across both cards and duck back to ~0.26 when speech resumes.
- No Ken Burns / scale tween on the cartoon video.

## The rest of the client's house style (apply when editing his videos)

- Hook: one strong line (e.g. "TRANSFORMASI SUKAN PAHANG"), Dato' on camera walking or greeting people.
- Voice: press-conference audio only; remove fillers (err, aa, hmm, "je lah", false starts, repeated words); let each last word ring out before cutting; soft fades.
- Content as numbered points (01 / 02 / 03) with a whoosh + point card at each new point.
- Don't repeat near-identical stage shots: compact them (e.g. 3-up triptychs) and alternate with situational footage (crowd, handshakes, performances, photo sessions).
- Burned-in Malay captions, key numbers in gold; ≤ 90 s.
