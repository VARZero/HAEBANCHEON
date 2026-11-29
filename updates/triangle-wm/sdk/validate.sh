#!/usr/bin/env bash
set -euo pipefail
sdk=$(cd "$(dirname "$0")" && pwd)
wm=${1:?usage: validate.sh NATIVE_WM_BINARY [OUTPUT]}
wm=$(realpath "$wm")
out=${2:-/var/tmp/boayo-sdk-check}
bash "$sdk/build.sh" "$out"
make -C "$out/examples" CPPFLAGS="-I$out/include" LDFLAGS="-L$out/lib"
gcc -O2 -Wall -Wextra -I"$out/include" "$sdk/tests/check_abi.c" \
 -L"$out/lib" -Wl,-rpath,"$out/lib" -lboayo -o "$out/check-abi"
"$out/check-abi"
BOAYO_LIBRARY="$out/lib/libboayo.so.1" LD_LIBRARY_PATH="$out/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
 PYTHONPATH="$out/python${PYTHONPATH:+:$PYTHONPATH}" python3 "$sdk/tests/test_sdk.py" \
 "$wm" "$out/examples/counter-c" "$out/examples/counter-cpp"
echo BOAYO_SDK_VALIDATION_PASS
