include validation/Makefile
export PYTHONPATH := validation/v2:$(PYTHONPATH)
W=validation/v2
build/v7-%2: $(W)/%2.cpp src/sim.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -ffp-contract=off -fopenmp -Wall -Wextra $(ARCH) $< -o $@
v2-data:
	$(PY) $(W)/second.py prepare
v2-forward: build/v7-local2
	$(PY) $(W)/second.py forecast
v2-moments:
	$(PY) $(W)/second.py moment
v2-merge:
	$(PY) $(W)/second.py combine
test-v2: build/v7-chains2
	$(PY) $(W)/test2.py
confirm-v2:
	$(PY) $(W)/batch2.py
