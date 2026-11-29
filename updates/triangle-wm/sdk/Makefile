# Rebuild the library with the board's native G++ (not needed for ordinary apps).
CXX = g++
CXXFLAGS = -O2 -std=c++17 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden
all: libboayo.so.1.0.0
libboayo.so.1.0.0: boayo.cpp boayo.h $(wildcard internal/*.hpp)
	$(CXX) $(CXXFLAGS) -shared -Wl,-soname,libboayo.so.1 -I. -Iinternal boayo.cpp -o $@
