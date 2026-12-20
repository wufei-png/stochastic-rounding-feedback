CXX ?= g++
ARCH ?= -march=x86-64-v3
export OMP_NUM_THREADS ?= 4
export OPENBLAS_NUM_THREADS = 1
export MKL_NUM_THREADS = 1
export MPLCONFIGDIR = $(CURDIR)/.local/mpl
PY = .venv/bin/python
build/sim: src/sim.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -ffp-contract=off -fopenmp -Wall -Wextra $(ARCH) $< -o $@

.PHONY: test
test: build/sim
	$(PY) src/check.py
