CXX ?= g++
CXXFLAGS ?= -O3 -march=native -std=c++17 -Wall -Wextra -pthread
LDLIBS ?= -lz -pthread
.PHONY: all test clean
all: mancala_analysis
mancala_analysis: src/analysis.cpp $(wildcard vendor/*.hpp)
	$(CXX) $(CXXFLAGS) -Ivendor $< -o $@ $(LDLIBS)
test: mancala_analysis
	python3 tests/test_analysis.py
clean:
	rm -f mancala_analysis test_solver/mancala
