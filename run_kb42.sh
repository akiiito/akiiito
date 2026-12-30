#!/bin/bash
# 第42話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB42
while [ "$(ls frames_KB42 | grep -c '^[0-9]*\.png$')" -lt 590 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB42'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB42/' + f)"
  /tmp/bvenv/bin/python create_kb42.py --stage light --res 1.0 >> /tmp/render_kb42.log 2>&1
done
ls frames_KB42 | grep -c '^[0-9]*\.png$'
