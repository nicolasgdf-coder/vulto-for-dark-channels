#!/bin/bash
# bash aplicativo/exemplos.sh ESTILO VIDEO.mp4  Faz o exemplo curto que aparece na escolha do estilo (até 10 s, leve)
O="$(dirname "$0")/../web/exemplos/$1"
T=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$2" | awk '{print ($1<10?$1:10)}'); F=$(awk "BEGIN{print $T-0.4}"); A=$(awk "BEGIN{print $T-0.6}")
ffmpeg -y -loglevel error -i "$2" -t $T -vf "scale=360:-2,fps=30,fade=t=out:st=$F:d=0.4" -af "afade=t=out:st=$A:d=0.6" -map_metadata -1 -c:v libx264 -preset slow -crf 28 -pix_fmt yuv420p -c:a aac -ac 1 -b:a 64k -movflags +faststart "$O.mp4"
ffmpeg -y -loglevel error -ss "${3:-2}" -i "$O.mp4" -frames:v 1 -q:v 4 "$O.jpg"
