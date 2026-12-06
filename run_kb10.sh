#!/bin/bash
# 第10話の本番描画：EEVEE（ソフトウェア）がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB10
while [ "$(ls frames_KB10 | grep -c '^[0-9]*\.png$')" -lt 1042 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB10'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB10/' + f)"
  /tmp/bvenv/bin/python create_kb10.py --stage light --res 1.0 >> /tmp/render_kb10.log 2>&1
done
ls frames_KB10 | grep -c '^[0-9]*\.png$'
