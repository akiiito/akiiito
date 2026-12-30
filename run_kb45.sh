#!/bin/bash
# 第45話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB45
while [ "$(ls frames_KB45 | grep -c '^[0-9]*\.png$')" -lt 642 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB45'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB45/' + f)"
  /tmp/bvenv/bin/python create_kb45.py --stage light --res 1.0 >> /tmp/render_kb45.log 2>&1
done
ls frames_KB45 | grep -c '^[0-9]*\.png$'
