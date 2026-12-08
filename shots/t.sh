#!/bin/sh
# 通しの確認の結果を文字で受け取る：  sh shots/t.sh <#t= の中身> [待ち時間ms]
EDGE="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
"$EDGE" --headless=new --disable-gpu --window-size=500,844 --dump-dom "http://127.0.0.1:8765/shots/frame.html?w=390&h=844&t=$1&wait=${2:-8000}" 2>/dev/null \
  | python -c "import sys,re,html;sys.stdout.reconfigure(encoding='utf-8');d=sys.stdin.buffer.read().decode('utf-8','replace');m=re.search(r'<pre id=\"res\">(.*?)</pre>',d,re.S);print(html.unescape(m.group(1)) if m else 'NO RESULT')"
