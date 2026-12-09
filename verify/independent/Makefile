# Makefile for Mancala-Basic independent solver & verifier
# - Linux: uses system g++ and system zlib (-lz)
# - Windows (w64devkit): uses bundled third_party/zlib-1.3.1 and static linking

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
    USE_BUNDLED_ZLIB ?= 1
    LDFLAGS_EXTRA ?= -static
else
    CC     ?= gcc
    CXX    ?= g++
    AR     ?= ar
    EXE    :=
    USE_BUNDLED_ZLIB ?= 0
    LDFLAGS_EXTRA ?=
endif

ZLIB_DIR := third_party/zlib-1.3.1
BUILD_DIR := build

ifeq ($(USE_BUNDLED_ZLIB),1)
    ZLIB_SRCS := \
        $(ZLIB_DIR)/adler32.c \
        $(ZLIB_DIR)/compress.c \
        $(ZLIB_DIR)/crc32.c \
        $(ZLIB_DIR)/deflate.c \
        $(ZLIB_DIR)/gzclose.c \
        $(ZLIB_DIR)/gzlib.c \
        $(ZLIB_DIR)/gzread.c \
        $(ZLIB_DIR)/gzwrite.c \
        $(ZLIB_DIR)/infback.c \
        $(ZLIB_DIR)/inffast.c \
        $(ZLIB_DIR)/inflate.c \
        $(ZLIB_DIR)/inftrees.c \
        $(ZLIB_DIR)/trees.c \
        $(ZLIB_DIR)/uncompr.c \
        $(ZLIB_DIR)/zutil.c
    ZLIB_OBJS := $(patsubst $(ZLIB_DIR)/%.c,$(BUILD_DIR)/zlib_%.o,$(ZLIB_SRCS))
    ZLIB_LIB  := $(BUILD_DIR)/libz.a
    ZLIB_CPPFLAGS := -I$(ZLIB_DIR)
    ZLIB_LDLIBS   := $(ZLIB_LIB)
else
    ZLIB_LIB      :=
    ZLIB_CPPFLAGS :=
    ZLIB_LDLIBS   := -lz
endif

COMMON_HDR := src/mancala_common.hpp

TARGETS := ref_solver$(EXE) check_local$(EXE) test_format_examples$(EXE) test_integration$(EXE)

.PHONY: all test clean

all: $(TARGETS)

test: all
	rm -f tests/results/01_format_examples.log
	./test_format_examples$(EXE) --out tests/results/01_format_examples.log
	./test_integration$(EXE) --bin-dir . --out tests/results/02_integration_and_mutations.log

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/zlib_%.o: $(ZLIB_DIR)/%.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/libz.a: $(ZLIB_OBJS)
	$(AR) rcs $@ $^

ref_solver$(EXE): src/ref_solver.cpp $(COMMON_HDR) $(ZLIB_LIB)
	$(CXX) $(CXXFLAGS) $(ZLIB_CPPFLAGS) $< $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

check_local$(EXE): src/check_local.cpp $(COMMON_HDR) $(ZLIB_LIB)
	$(CXX) $(CXXFLAGS) $(ZLIB_CPPFLAGS) $< $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

test_format_examples$(EXE): tests/test_format_examples.cpp $(COMMON_HDR) $(ZLIB_LIB)
	$(CXX) $(CXXFLAGS) $(ZLIB_CPPFLAGS) $< $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

test_integration$(EXE): tests/test_integration.cpp $(COMMON_HDR) $(ZLIB_LIB)
	$(CXX) $(CXXFLAGS) $(ZLIB_CPPFLAGS) $< $(ZLIB_LDLIBS) $(LDFLAGS_EXTRA) -o $@

clean:
	rm -rf $(BUILD_DIR) ref_solver$(EXE) check_local$(EXE) test_format_examples$(EXE) test_integration$(EXE)
