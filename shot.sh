#!/bin/sh
# 画面の確認用（先に python devserver.py を動かしておく。Windows の Git Bash と Edge を想定）
#   sh shot.sh <名前> <幅> <高さ> <#t= の中身> [待ち時間ms]
cd "$(dirname "$0")"
EDGE="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
OUT="$(pwd -W)/shots/$1.png"
W=$2; [ "$W" -lt 500 ] && W=500
"$EDGE" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=$W,$3 \
  --screenshot="$OUT" "http://127.0.0.1:8765/shots/frame.html?w=$2&h=$3&t=$4&wait=${5:-4000}" 2>&1 | grep -c written
