CC = gcc
CXX = g++
CFLAGS = -O2 -Wall -Wextra
CXXFLAGS = -O2 -Wall -Wextra -std=c++17
CPPFLAGS ?=
LDFLAGS ?=
LDLIBS = -lboayo
.PHONY: all clean
all: counter-c counter-cpp
counter-c: counter.c
	$(CC) $(CPPFLAGS) $(CFLAGS) $< $(LDFLAGS) $(LDLIBS) -o $@
counter-cpp: counter.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< $(LDFLAGS) $(LDLIBS) -o $@
clean:
	rm -f counter-c counter-cpp
