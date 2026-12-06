#!/bin/bash
# 第11話の本番描画：EEVEE（ソフトウェア）がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB11
while [ "$(ls frames_KB11 | grep -c '^[0-9]*\.png$')" -lt 1229 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB11'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB11/' + f)"
  /tmp/bvenv/bin/python create_kb11.py --stage light --res 1.0 >> /tmp/render_kb11.log 2>&1
done
ls frames_KB11 | grep -c '^[0-9]*\.png$'
