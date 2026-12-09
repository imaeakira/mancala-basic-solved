CXX ?= g++
CXXFLAGS ?= -O3 -march=native -std=c++17 -Wall -Wextra -pthread
LDLIBS ?= -lz -pthread
.PHONY: all test clean
all: mancala
mancala: src/main.cpp src/core.hpp src/store.hpp src/solver.hpp src/sha256.hpp src/report.hpp src/reach.hpp
	$(CXX) $(CXXFLAGS) src/main.cpp -o $@ $(LDLIBS)
tests/test_core: tests/test_core.cpp src/core.hpp src/store.hpp src/sha256.hpp src/report.hpp legacy_src/engine.hpp
	$(CXX) $(CXXFLAGS) -Wno-misleading-indentation tests/test_core.cpp -o $@ $(LDLIBS)
tests/reach_oracle: tests/reach_oracle.cpp
	$(CXX) $(CXXFLAGS) -Wno-misleading-indentation $< -o $@

test: mancala tests/test_core tests/reach_oracle
	python3 tests/run_tests.py
	python3 tests/test_reach.py
clean:
	rm -f mancala tests/test_core tests/reach_oracle

.PHONY: test-reach-full
test-reach-full: mancala
	python3 tests/test_reach_full.py
