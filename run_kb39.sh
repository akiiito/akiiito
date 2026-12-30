#!/bin/bash
# 第39話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB39
while [ "$(ls frames_KB39 | grep -c '^[0-9]*\.png$')" -lt 607 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB39'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB39/' + f)"
  /tmp/bvenv/bin/python create_kb39.py --stage light --res 1.0 >> /tmp/render_kb39.log 2>&1
done
ls frames_KB39 | grep -c '^[0-9]*\.png$'
