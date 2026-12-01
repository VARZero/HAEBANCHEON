#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
out=${1:-/var/tmp/triangle-usability-v25/host}
constants=${2:-/var/tmp/triangle-keyboard-v16/userland}
mkdir -p "$out"
for name in tile_geometry.hpp tile_neighbors.hpp fixed_trig_table.hpp primitive_init.h; do
  if [[ ! -f "$out/$name" ]]; then cp "$constants/$name" "$out/$name"; fi
done
python3 updates/triangle-wm/tools/prepare_fixed.py "$out/src"
native=updates/boayo-tilebatch-v14/software/boayo/native/src
flags=(-std=c++17 -O1 -g -DFIXED_TRIG_TABLES -I"$native" -Ivariants/l1-16k-dma3-lru-ram/software/bosio/include -I"$out")
for test in check_control_cache check_large_controls; do
  g++ "${flags[@]}" -DMARKER_ENGINE_HEADER="\"$out/src/triangle_wm.cpp\"" "updates/triangle-wm/tests/$test.cpp" "$out/src/fixed_reference.cpp" -o "$out/$test"
  "$out/$test"
done
g++ -std=c++17 -O2 updates/triangle-wm/tests/check_ui_samples.cpp -o "$out/check-ui-samples"
"$out/check-ui-samples"
g++ "${flags[@]}" -fsanitize=address,undefined -fno-omit-frame-pointer -DMARKER_ENGINE_HEADER="\"$out/src/triangle_wm.cpp\"" updates/triangle-wm/tests/check_control_cache.cpp "$out/src/fixed_reference.cpp" -o "$out/check-control-cache-san"
"$out/check-control-cache-san"
echo CONTROL_CACHE_VALIDATION_PASS
