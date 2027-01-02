#!/bin/bash
# リアルPOV実験 第1案の本番描画（720x1280・途中から再開できる）
cd "$(dirname "$0")"
while [ "$(ls frames_RPOV1 2>/dev/null | grep -c '^[0-9]*\.png$')" -lt 288 ]; do
  /tmp/bvenv/bin/python real_pov1.py --res 0.6667 --samples 12 >> /tmp/render_rpov1.log 2>&1
done
