#!/usr/bin/env bash
set -euo pipefail
sdk=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$sdk/../../.." && pwd)
out=${1:-/var/tmp/boayo-sdk}
compiler=${CXX:-g++}
native="$repo/updates/boayo-tilebatch-v14/software/boayo/native"
mkdir -p "$out/lib" "$out/include" "$out/python" "$out/examples" "$out/tests" "$out/source/internal"
"$compiler" -std=c++17 -O2 -fPIC -shared -fvisibility=hidden -fvisibility-inlines-hidden \
 -Wl,-soname,libboayo.so.1 -I"$sdk/include" -I"$repo/updates/triangle-wm/src" -I"$native/src" \
 "$sdk/src/boayo.cpp" -o "$out/lib/libboayo.so.1.0.0"
ln -sfn libboayo.so.1.0.0 "$out/lib/libboayo.so.1"
ln -sfn libboayo.so.1 "$out/lib/libboayo.so"
cp "$sdk/include/boayo.h" "$sdk/include/boayo.hpp" "$out/include/"
cp -r "$sdk/python/boayo" "$out/python/"
find "$out" -type d -name __pycache__ -exec rm -r -- {} +
cp "$sdk/examples/"* "$out/examples/"
rm -f "$out/examples/counter-c" "$out/examples/counter-cpp"
cp "$sdk/tests/test_sdk.py" "$out/tests/"
cp "$repo/updates/triangle-wm/tests/example_test_support.py" "$repo/updates/triangle-wm/tests/binary_test_wire.py" "$out/tests/"
cp "$sdk/README.md" "$sdk/boayo-sdk" "$sdk/install.py" "$out/"
cp "$repo/software/userland/fix_native_cxx.py" "$out/"
cp "$repo/updates/triangle-wm/assets/NotoSansKR-OFL.txt" "$out/"
cp "$sdk/src/boayo.cpp" "$sdk/Makefile" "$out/source/"
cp "$sdk/include/"* "$out/source/"
for name in app_ui.hpp content.hpp ui_text.hpp ui_font_generated.hpp document_font_generated.hpp;do cp "$repo/updates/triangle-wm/src/$name" "$out/source/internal/";done
for name in common.hpp geometry.hpp ipc.hpp binary_wire.hpp;do cp "$native/src/$name" "$out/source/internal/";done
# common.hpp resolves ../vendor/json.hpp; preserve that relative layout.
mkdir -p "$out/source/vendor"
cp "$native/vendor/json.hpp" "$out/source/vendor/"
cp "$native/vendor/json-LICENSE.MIT" "$out/source/vendor/"
chmod +x "$out/boayo-sdk"
python3 - "$out" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]); files={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob('*')) if f.is_file() and not f.is_symlink() and f.name!='manifest.json' and '__pycache__' not in f.parts and f.suffix!='.pyc'}
(p/'manifest.json').write_text(json.dumps(dict(sdk='1.0.0',abi=1,files=files),indent=2)+'\n')
PY
tar --exclude=__pycache__ -czf "$out.tar.gz" -C "$out" .
echo "BOAYO_SDK_BUILD_PASS $out.tar.gz"
