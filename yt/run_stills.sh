#!/bin/bash
# 止め絵を全部描く。EEVEE がときどき落ちるので、全部そろうまで何度でも再開する。
#   bash yt/run_stills.sh [res] [outdir] [ep]     例：bash yt/run_stills.sh 0.4 yt/stills_test2 2
cd "$(dirname "$0")/.."
# 2026-12-30：新しい機械の CPU で、Mesa（llvmpipe）が AVX-512 FP16 の命令を作って「Illegal instruction」で落ちた → CPU の機能を AVX までにしぼる
export GALLIUM_OVERRIDE_CPU_CAPS=${GALLIUM_OVERRIDE_CPU_CAPS:-avx}
RES=${1:-1.0}; EP=${3:-1}; OUT=${2:-yt/stills_ep$EP}
N=$(python3 -c "import sys; sys.path.insert(0,'yt'); from ep${EP}_shots import SHOTS; print(len(SHOTS))")
mkdir -p "$OUT"
for i in $(seq 1 30); do
  have=$(ls "$OUT" | grep -c '^s_.*\.json$')
  [ "$have" -ge "$N" ] && break
  find "$OUT" -name '*_tmp.png' -delete
  /tmp/bvenv/bin/python yt/render_ep${EP}.py --res "$RES" --out "$OUT" >> /tmp/render_yt_ep${EP}.log 2>&1
done
ls "$OUT" | grep -c '^s_.*\.json$'
