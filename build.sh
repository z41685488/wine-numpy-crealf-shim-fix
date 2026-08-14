#!/bin/sh
# build.sh - compile the ucrtmath.dll shim with mingw-w64.
#
#   ./build.sh                  # use the bundled math_shim.def
#   ./build.sh /path/ucrtbase.dll   # regenerate math_shim.def from a real
#                                   # Windows ucrtbase.dll first
#
# Requires: mingw-w64 (x86_64-w64-mingw32-gcc) on Debian 12.
set -e

cd "$(dirname "$0")"

if [ -n "$1" ]; then
    echo ">> regenerating math_shim.def from $1"
    python3 gen_math_shim.py "$1" > math_shim.def
fi

echo ">> compiling ucrtmath.dll"
x86_64-w64-mingw32-gcc -shared -O2 \
    -o ucrtmath.dll \
    ucrt_fix.c \
    math_shim.def \
    -Wl,--enable-stdcall-fixup

ls -l ucrtmath.dll
echo ">> done"
