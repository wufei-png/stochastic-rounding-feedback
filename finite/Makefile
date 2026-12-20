# Invoke with make -f finite/Makefile from repository root.
include Makefile
export PYTHONPATH := src:finite/src
export OMP_NUM_THREADS = 6
export OMP_PLACES = cores
export OMP_PROC_BIND = spread
F = finite/src
OUT = runs/finite
build/paired: $(F)/paired.cpp src/sim.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -ffp-contract=off -fopenmp -Wall -Wextra $(ARCH) $< -o $@

.PHONY: paired-test history forecast confirm verify-finite
paired-test: build/paired build/sim
	$(PY) $(F)/sanity.py
history:
	$(PY) $(F)/history.py runs/finite-dev
forecast:
	$(PY) $(F)/forecast.py runs/finite-prediction
confirm:
	$(PY) $(F)/driver.py
verify-finite:
	$(PY) $(F)/verify_finite.py
