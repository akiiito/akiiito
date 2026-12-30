#!/bin/bash
# 第44話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB44
while [ "$(ls frames_KB44 | grep -c '^[0-9]*\.png$')" -lt 625 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB44'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB44/' + f)"
  /tmp/bvenv/bin/python create_kb44.py --stage light --res 1.0 >> /tmp/render_kb44.log 2>&1
done
ls frames_KB44 | grep -c '^[0-9]*\.png$'
