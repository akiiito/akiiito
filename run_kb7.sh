#!/bin/bash
# 第7話の本番描画：EEVEE（ソフトウェア）がときどき落ちるので、全コマそろうまで何度でも再開する
cd "$(dirname "$0")"
mkdir -p frames_KB7
while [ "$(ls frames_KB7 | grep -c '^[0-9]*\.png$')" -lt 924 ]; do
  python3 -c "
import os
for f in os.listdir('frames_KB7'):
    if f.endswith('_tmp.png') or f.endswith('.cp'): os.remove('frames_KB7/' + f)"
  /tmp/bvenv/bin/python create_kb7.py --stage light --res 1.0 >> /tmp/render_kb7.log 2>&1
done
ls frames_KB7 | grep -c '^[0-9]*\.png$'
