#!/bin/bash
# 止め絵を全部描く。EEVEE がときどき落ちるので、全部そろうまで何度でも再開する。
#   bash yt/run_stills.sh [res] [outdir]
cd "$(dirname "$0")/.."
RES=${1:-1.0}; OUT=${2:-yt/stills_ep1}
N=$(python3 -c "import sys; sys.path.insert(0,'yt'); from ep1_shots import SHOTS; print(len(SHOTS))")
mkdir -p "$OUT"
for i in $(seq 1 30); do
  have=$(ls "$OUT" | grep -c '^s_.*[^p]\.png$')
  [ "$have" -ge "$N" ] && break
  find "$OUT" -name '*_tmp.png' -delete
  /tmp/bvenv/bin/python yt/render_ep1.py --res "$RES" --out "$OUT" >> /tmp/render_yt_ep1.log 2>&1
done
ls "$OUT" | grep -c '^s_.*\.png$'
