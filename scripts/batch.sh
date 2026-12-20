#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p runs/formal .local
file=runs/formal/console-$(date +%s).log
trap 'echo "$?" >runs/formal/exit-code' EXIT
make formal >"$file" 2>&1
