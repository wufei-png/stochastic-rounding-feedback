#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p runs/channel
log=runs/channel/attempt-$(date +%s)
mkdir "$log"
echo running > "$log/status"
(while true; do date -u > "$log/heartbeat"; sleep 20; done) &
pulse=$!
finish_channel() {
  code=$?
  kill "$pulse" 2>/dev/null || true
  echo "$code" > "$log/status"
  echo "$code" >runs/channel/exit-code
}
trap finish_channel EXIT
/usr/bin/time -v make channel >"$log/console.log" 2>&1
