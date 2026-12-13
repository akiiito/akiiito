#!/bin/bash
# 第31話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB31
while [ "$(ls frames_KB31 | grep -c '^[0-9]*\.png$')" -lt 826 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB31'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB31/' + f)"
  /tmp/bvenv/bin/python create_kb31.py --stage light --res 1.0 >> /tmp/render_kb31.log 2>&1
done
ls frames_KB31 | grep -c '^[0-9]*\.png$'
