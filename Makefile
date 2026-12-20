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

.PHONY: quick formal figures predict
quick:
	$(PY) src/run.py --quick

formal:
	$(PY) src/run.py

predict:
	$(PY) src/theory.py runs/prediction-only

figures:
	$(PY) src/plot.py results figures

build/channel: src/channel.cpp src/sim.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -ffp-contract=off -fopenmp -Wall -Wextra $(ARCH) $< -o $@

.PHONY: channel
channel: build/channel
	$(PY) src/channel.py
