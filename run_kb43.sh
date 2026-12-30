#!/bin/bash
# 第43話の本番描画：EEVEE がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB43
while [ "$(ls frames_KB43 | grep -c '^[0-9]*\.png$')" -lt 618 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB43'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB43/' + f)"
  /tmp/bvenv/bin/python create_kb43.py --stage light --res 1.0 >> /tmp/render_kb43.log 2>&1
done
ls frames_KB43 | grep -c '^[0-9]*\.png$'
