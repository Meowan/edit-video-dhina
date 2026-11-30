#!/bin/bash
# Cut list: clip start duration
set -e
S=/tmp/claude-0/-home-user-edit-video-dhina/c11b8f7d-4831-546c-9210-7c952fe8ba27/scratchpad
mkdir -p $S/seg; cd $S
i=0; : > seg/list.txt
while read c st d; do
  [ -z "$c" ] && continue
  n=$(printf "%02d" $i)
  ffmpeg -nostdin -v error -y -ss $st -t $d -i src/IMG_$c.MOV \
    -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,eq=saturation=1.15:contrast=1.04" \
    -af "aresample=48000" -ac 2 -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k seg/$n.mp4
  echo "file '$n.mp4'" >> seg/list.txt; i=$((i+1))
done <<'L'
2404 0.0 2.6
2359 2.6 2.4
2362 3.0 3.0
2363 0.0 2.5
2367 1.5 2.5
2370 0.6 2.5
2372 2.0 2.4
2374 0.3 2.2
2377 3.4 2.5
2378 3.0 2.0
2380 1.5 2.5
2382 1.0 2.4
2383 1.5 2.2
2386 0.8 2.2
2387 2.0 2.5
2388 1.0 2.4
2390 1.5 2.5
2394 6.0 2.5
2395 2.0 2.4
2396 4.0 2.5
2397 3.0 2.6
2398 5.0 2.4
2399 3.0 2.6
2400 4.5 2.4
2401 4.5 2.4
2402 6.0 2.5
2403 8.0 3.0
2405 3.0 2.5
2406 8.0 3.0
2407 7.0 3.0
2369 4.0 2.0
2389 0.4 2.5
2334 1.0 2.6
L
ffmpeg -v error -y -f concat -safe 0 -i seg/list.txt -c copy body.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 body.mp4
