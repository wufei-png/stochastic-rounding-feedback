#!/bin/bash
# Run from repository root. No writes under validation/.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=6 MPLCONFIGDIR="$PWD/.local/mpl"
export PYTHONPATH=src:finite/extra:finite/src:validation/src
py=.venv/bin/python
a=runs/validation
b=runs/validation2
verify_both() {
    "$py" validation/src/verify7.py "$1"
    "$py" validation/v2/verify2.py "$1"
    "$py" validation/crossing.py | cmp - validation/crossing.txt
    "$py" validation/short.py | cmp - validation/short.txt
    "$py" validation/summary.py | cmp - validation/summary.txt
    "$py" validation/enclosure.py
    cmp "$a/enclosure.csv" validation/enclosure.csv
    "$py" validation/figure.py
}
rebuild_inputs() {
    "$py" -c 'from design7 import prepare,base;prepare(base/"precalc")'
    make -f validation/v2/Makefile v2-data
    for f in problems.json jobs.csv; do
        cmp "$a/precalc/$f" validation/frozen/"$f"
        cmp "$b/precalc/$f" validation/v2/frozen/"$f"
    done
}
rebuild_forecasts() {
    make -f validation/Makefile predict-v7
    make -f validation/v2/Makefile v2-forward v2-moments v2-merge
    cmp "$b/precalc/predictions.csv" validation/v2/frozen/predictions.csv
}
rebuild_endpoints() {
    make -f validation/Makefile confirm-v7
    make -f validation/v2/Makefile confirm-v2
}
post_check() {
    verify_both compare
    "$py" validation/src/inspect7.py
    "$py" validation/v2/diagnosis.py
    cmp "$a/development.csv" validation/v2/development.csv
    cmp "$b/diagnosis.csv" validation/v2/diagnosis.csv
    "$py" validation/recheck.py
}
case "${1:-verify}" in
    verify) verify_both sealed ;;
    inputs) rebuild_inputs ;;
    forecasts) rebuild_forecasts ;;
    endpoints) rebuild_endpoints ;;
    compare) post_check ;;
    full) verify_both sealed; rebuild_inputs; rebuild_forecasts; rebuild_endpoints; post_check ;;
    *) echo "usage: bash validation/replay.sh verify|inputs|forecasts|endpoints|compare|full" >&2; exit 1 ;;
esac
