#!/bin/bash
# 第8話の本番描画：EEVEE（ソフトウェア）がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB8
while [ "$(ls frames_KB8 | grep -c '^[0-9]*\.png$')" -lt 926 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB8'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB8/' + f)"
  /tmp/bvenv/bin/python create_kb8.py --stage light --res 1.0 >> /tmp/render_kb8.log 2>&1
done
ls frames_KB8 | grep -c '^[0-9]*\.png$'
