#!/bin/bash
# 第48話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB48
while [ "$(ls frames_KB48 | grep -c '^[0-9]*\.png$')" -lt 614 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB48'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB48/' + f)"
  /tmp/bvenv/bin/python create_kb48.py --stage light --res 1.0 >> /tmp/render_kb48.log 2>&1
done
ls frames_KB48 | grep -c '^[0-9]*\.png$'
