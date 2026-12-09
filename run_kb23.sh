#!/bin/bash
# 第23話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB23
while [ "$(ls frames_KB23 | grep -c '^[0-9]*\.png$')" -lt 871 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB23'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB23/' + f)"
  /tmp/bvenv/bin/python create_kb23.py --stage light --res 1.0 >> /tmp/render_kb23.log 2>&1
done
ls frames_KB23 | grep -c '^[0-9]*\.png$'
