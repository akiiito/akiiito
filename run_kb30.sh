#!/bin/bash
# 第30話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB30
while [ "$(ls frames_KB30 | grep -c '^[0-9]*\.png$')" -lt 826 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB30'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB30/' + f)"
  /tmp/bvenv/bin/python create_kb30.py --stage light --res 1.0 >> /tmp/render_kb30.log 2>&1
done
ls frames_KB30 | grep -c '^[0-9]*\.png$'
