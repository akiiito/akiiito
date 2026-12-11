#!/bin/bash
# 第28話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB28
while [ "$(ls frames_KB28 | grep -c '^[0-9]*\.png$')" -lt 826 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB28'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB28/' + f)"
  /tmp/bvenv/bin/python create_kb28.py --stage light --res 1.0 >> /tmp/render_kb28.log 2>&1
done
ls frames_KB28 | grep -c '^[0-9]*\.png$'
