include finite/Makefile
E = finite/extra
X = runs/finite-extra
build/bracket: $(E)/bracket.cpp src/sim.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -ffp-contract=off -fopenmp -Wall -Wextra $(ARCH) $< -o $@

.PHONY: compare-finite regression tiny old-replay
compare-finite:
	$(PY) $(F)/verify_finite.py --compare
regression: build/bracket
	$(PY) $(E)/regression.py
tiny:
	$(PY) $(E)/small.py
old-replay: history regression
	$(PY) -c "from pathlib import Path; from run import check_tables; check_tables(Path('runs/finite-dev'),Path('finite/frozen'))"
.PHONY: counts diagrams
counts:
	$(PY) $(E)/counts.py
diagrams:
	$(PY) $(E)/plot.py

build/transmission: $(E)/transmission.cpp src/sim.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -ffp-contract=off -fopenmp -Wall -Wextra $(ARCH) $< -o $@

.PHONY: transmission
transmission: build/transmission
	$(PY) $(E)/transmission.py
.PHONY: weak
weak:
	$(PY) $(E)/weak.py
.PHONY: diagnostics followup
diagnostics: weak
	$(PY) $(E)/diagnostics.py
followup: old-replay transmission tiny counts diagnostics
	$(PY) $(E)/verify_extra.py --compare

.PHONY: verify-extra
verify-extra:
	$(PY) $(E)/verify_extra.py
