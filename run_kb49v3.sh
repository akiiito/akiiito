#!/bin/bash
# 第49話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB49v3
while [ "$(ls frames_KB49v3 | grep -c '^[0-9]*\.png$')" -lt 598 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB49v3'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB49v3/' + f)"
  /tmp/bvenv/bin/python create_kb49v3.py --stage light --res 1.0 >> /tmp/render_kb49v3.log 2>&1
done
ls frames_KB49v3 | grep -c '^[0-9]*\.png$'
