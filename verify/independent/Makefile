# Makefile for Mancala-Basic independent solver & verifier
# - Linux: uses system g++ and system zlib (-lz)
# - Windows (w64devkit): uses a separately installed zlib (-lz) and static linking;
#   pass its location with ZLIB_CFLAGS=-I<zlib>/include ZLIB_LDFLAGS=-L<zlib>/lib

CXXFLAGS ?= -std=c++17 -O3 -Wall -Wextra -pthread
CFLAGS   ?= -O3 -Wall

ifeq ($(OS),Windows_NT)
    # w64devkit の置き場。違う所なら make W64BIN=<w64devkit>/bin のように渡す
    W64BIN ?= C:/w64devkit/bin
    SHELL  := $(W64BIN)/sh.exe
    export PATH := $(W64BIN);$(PATH)
    CC     := $(W64BIN)/gcc.exe
    CXX    := $(W64BIN)/g++.exe
    AR     := $(W64BIN)/ar.exe
    EXE    := .exe
    LDFLAGS_EXTRA ?= -static
else
    CC     ?= gcc
    CXX    ?= g++
    AR     ?= ar
    EXE    :=
    LDFLAGS_EXTRA ?=
endif

BUILD_DIR := build
ZLIB_CFLAGS ?=
ZLIB_LDFLAGS ?=
ZLIB_LDLIBS := -lz

COMMON_HDR := src/mancala_common.hpp

TARGETS := ref_solver$(EXE) check_local$(EXE) test_format_examples$(EXE) test_integration$(EXE)

.PHONY: all test clean

all: $(TARGETS)

test: all
	rm -f tests/results/01_format_examples.log
	./test_format_examples$(EXE) --out tests/results/01_format_examples.log
	./test_integration$(EXE) --bin-dir . --out tests/results/02_integration_and_mutations.log

ref_solver$(EXE): src/ref_solver.cpp $(COMMON_HDR)
	$(CXX) $(CXXFLAGS) $(ZLIB_CFLAGS) $< $(ZLIB_LDFLAGS) $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

check_local$(EXE): src/check_local.cpp $(COMMON_HDR)
	$(CXX) $(CXXFLAGS) $(ZLIB_CFLAGS) $< $(ZLIB_LDFLAGS) $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

test_format_examples$(EXE): tests/test_format_examples.cpp $(COMMON_HDR)
	$(CXX) $(CXXFLAGS) $(ZLIB_CFLAGS) $< $(ZLIB_LDFLAGS) $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

test_integration$(EXE): tests/test_integration.cpp $(COMMON_HDR)
	$(CXX) $(CXXFLAGS) $(ZLIB_CFLAGS) $< $(ZLIB_LDFLAGS) $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

clean:
	rm -rf $(BUILD_DIR) ref_solver$(EXE) check_local$(EXE) test_format_examples$(EXE) test_integration$(EXE)
