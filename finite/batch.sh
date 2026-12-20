#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p runs/finite
file=runs/finite/console-$(date +%s).log
trap 'echo "$?" >runs/finite/exit-code' EXIT
make -f finite/Makefile confirm >"$file" 2>&1
