#!/bin/bash
# 第13話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB13
while [ "$(ls frames_KB13 | grep -c '^[0-9]*\.png$')" -lt 850 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB13'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB13/' + f)"
  /tmp/bvenv/bin/python create_kb13.py --stage light --res 1.0 >> /tmp/render_kb13.log 2>&1
done
ls frames_KB13 | grep -c '^[0-9]*\.png$'
