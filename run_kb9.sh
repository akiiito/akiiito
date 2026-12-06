#!/bin/bash
# 第9話の本番描画：EEVEE（ソフトウェア）がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB9
while [ "$(ls frames_KB9 | grep -c '^[0-9]*\.png$')" -lt 960 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB9'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB9/' + f)"
  /tmp/bvenv/bin/python create_kb9.py --stage light --res 1.0 >> /tmp/render_kb9.log 2>&1
done
ls frames_KB9 | grep -c '^[0-9]*\.png$'
