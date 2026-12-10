CXX ?= g++
CXXFLAGS ?= -O3 -march=native -std=c++17 -Wall -Wextra -pthread
ROOT := ../..
.PHONY: all clean test test-full test-high reference-solver
all: reach42
reach42: reach42.cpp web.hpp $(ROOT)/solver/src/core.hpp $(ROOT)/solver/src/store.hpp $(ROOT)/solver/src/reach.hpp $(ROOT)/solver/src/sha256.hpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lz -pthread
clean:
	rm -f reach42 compare_ref reference_compact
reference-solver:
	$(MAKE) -C $(ROOT)/solver
test: reach42 compare_ref reference_compact reference-solver
	python3 test_reach42.py quick $(ARGS)
test-full: reach42 compare_ref reference_compact reference-solver
	python3 test_reach42.py full $(ARGS)
test-high: reach42
	python3 test_reach42.py high $(ARGS)

compare_ref: compare_ref.cpp $(ROOT)/solver/src/core.hpp
	$(CXX) $(CXXFLAGS) $< -o $@ -pthread

reference_compact: reference_compact.cpp reference_compact.hpp $(ROOT)/solver/src/core.hpp $(ROOT)/solver/src/store.hpp $(ROOT)/solver/src/sha256.hpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lz -pthread
