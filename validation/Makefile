include Makefile
export PYTHONPATH := src:finite/extra:finite/src:validation/src
export OMP_NUM_THREADS = 6
export OMP_PLACES = cores
export OMP_PROC_BIND = spread
V=validation/src
build/v7-%: $(V)/%.cpp src/sim.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -ffp-contract=off -fopenmp -Wall -Wextra $(ARCH) $< -o $@
local-v7: build/v7-local
	$(PY) $(V)/local.py
math-v7:
	$(PY) $(V)/forecast7.py
