#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
out=${1:-/var/tmp/triangle-wm-rect-v27}
mkdir -p "$out/host"
out=$(realpath "$out")
native=updates/boayo-tilebatch-v14/software/boayo/native/src
for name in tile_geometry.hpp tile_neighbors.hpp fixed_trig_table.hpp primitive_init.h; do cp "$out/userland/$name" "$out/host/";done
python3 updates/triangle-wm/tools/prepare_fixed.py "$out/host/src"
include=(-I"$native" -Ivariants/l1-16k-dma3-lru-ram/software/bosio/include -I"$out/host" -I"$out/host/src")
g++ -std=c++17 -O1 -pthread -DFIXED_TRIG_TABLES "${include[@]}" "$out/host/src/boayo_service.cpp" "$out/host/src/fixed_reference.cpp" -o "$out/host/triangle-boayo"
g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/src/example_apps.cpp -o "$out/host/triangle-examples-host"
g++ -std=c++17 -O1 -I"$native" updates/triangle-wm/tests/bench_window_shape.cpp -o "$out/host/bench-window-shape"
g++ -std=c++17 -O1 -DFIXED_TRIG_TABLES "${include[@]}" -DRECT_ENGINE_HEADER="\"$out/host/src/triangle_wm.cpp\"" updates/triangle-wm/tests/check_rect_scene.cpp "$out/host/src/fixed_reference.cpp" -o "$out/host/check-rect-scene"
"$out/host/check-rect-scene"
python3 updates/triangle-wm/tests/test_rect_controls.py "$out/host/triangle-boayo"
# The same clients run against each WM mode; the SDK remains request-only.
for shape in tile rect; do
 export TRIANGLE_WINDOW_SHAPE=$shape
 python3 updates/triangle-wm/tests/test_keyboard_controls.py "$out/host/triangle-boayo"
 python3 updates/triangle-wm/tests/test_home_activation.py "$out/host/triangle-boayo" "$out/host/triangle-examples-host"
 python3 updates/triangle-wm/tests/test_desktop_apps.py "$out/host/triangle-boayo" "$out/host/triangle-examples-host" "$PWD/updates/triangle-wm/config/apps.json"
 bash updates/triangle-wm/sdk/validate.sh "$out/host/triangle-boayo" "$out/sdk-$shape"
done
echo PASS_SHAPE_INTEGRATION_TILE_AND_RECT
