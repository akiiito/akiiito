#!/bin/bash
# 第16話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB16
while [ "$(ls frames_KB16 | grep -c '^[0-9]*\.png$')" -lt 900 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB16'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB16/' + f)"
  /tmp/bvenv/bin/python create_kb16.py --stage light --res 1.0 >> /tmp/render_kb16.log 2>&1
done
ls frames_KB16 | grep -c '^[0-9]*\.png$'
