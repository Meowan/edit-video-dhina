#!/bin/bash
set -e
S=/tmp/claude-0/-home-user-edit-video-dhina/c11b8f7d-4831-546c-9210-7c952fe8ba27/scratchpad; cd $S
F=/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf
OUT=/home/user/edit-video-dhina/output; mkdir -p $OUT
BD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 body.mp4)
FO=$(python3 -c "print($BD-0.5)")
# Body with title + fades
ffmpeg -nostdin -v error -y -i body.mp4 -vf "fade=in:0:15,fade=out:st=$FO:d=0.5,\
drawtext=fontfile=$F:text='RATU CANTIK ORANG ASLI':fontsize=78:fontcolor=white:borderw=5:bordercolor=0x5a1a6e:x=(w-tw)/2:y=h*0.16:alpha='if(lt(t,0.4),0,if(lt(t,1),(t-0.4)/0.6,if(lt(t,4.4),1,if(lt(t,5),(5-t)/0.6,0))))',\
drawtext=fontfile=$F:text='Karnival Pesona Wanita  |  DUN Dong':fontsize=46:fontcolor=0xffe066:borderw=4:bordercolor=black:x=(w-tw)/2:y=h*0.16+105:alpha='if(lt(t,0.8),0,if(lt(t,1.4),(t-0.8)/0.6,if(lt(t,4.4),1,if(lt(t,5),(5-t)/0.6,0))))'" \
  -c:v libx264 -preset medium -crf 24 -maxrate 7M -bufsize 14M -pix_fmt yuv420p -c:a copy body_t.mp4
# Outro to 30fps h264
ffmpeg -nostdin -v error -y -i /root/.claude/uploads/c11b8f7d-4831-546c-9210-7c952fe8ba27/bcda5816-outro_YB.MOV -vf "scale=1080:1920,fps=30,setsar=1,format=yuv420p" -af aresample=48000 -ac 2 -c:v libx264 -crf 18 -c:a aac -b:a 160k outro.mp4
printf "file 'body_t.mp4'\nfile 'outro.mp4'\n" > final_list.txt
ffmpeg -nostdin -v error -y -f concat -safe 0 -i final_list.txt -c copy joined.mp4
# Version without added music (ambient + outro audio)
ffmpeg -nostdin -v error -y -i joined.mp4 -c:v copy -af loudnorm=I=-16:TP=-1.5 -c:a aac -b:a 192k $OUT/RatuCantikOrangAsli_TanpaMuzik.mp4
# Version with music: music under body, ambient low, outro audio after
if [ -f music/gen.wav ]; then
ffmpeg -nostdin -v error -y -i joined.mp4 -i music/gen.wav -filter_complex \
"[0:a]volume='if(lt(t,$BD),0.22,1.0)':eval=frame[amb];\
[1:a]atrim=0:$BD,asetpts=N/SR/TB,afade=t=in:d=0.5,afade=t=out:st=$(python3 -c "print($BD-2)"):d=2,aresample=48000,volume=0.9[mus];\
[amb][mus]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k $OUT/RatuCantikOrangAsli_Final.mp4
fi
ls -la $OUT; for f in $OUT/*.mp4; do ffprobe -v error -show_entries format=duration -of csv=p=0 $f; done
