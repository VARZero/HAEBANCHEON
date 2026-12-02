#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$repo"
out=${1:-/var/tmp/triangle-keyboard-v16/host}
reports=${TRIANGLE_REPORTS_DIR:-$(dirname "$out")/validation}
mkdir -p "$out" "$reports"
exec > >(tee "$reports/native.log") 2>&1
constants=${TRIANGLE_CONSTANTS_DIR:-/var/tmp/triangle-keyboard-v16/userland}
for name in tile_geometry.hpp tile_neighbors.hpp fixed_trig_table.hpp primitive_init.h;do cp "$constants/$name" "$out/$name";done
native=updates/boayo-tilebatch-v14/software/boayo/native/src
python3 updates/triangle-wm/tools/prepare_fixed.py "$out/src"
g++ -std=c++17 -O1 -pthread -DFIXED_TRIG_TABLES -I"$native" -Ivariants/l1-16k-dma3-lru-ram/software/bosio/include -I"$out" -I"$out/src" "$out/src/boayo_service.cpp" "$out/src/fixed_reference.cpp" -o "$out/triangle-boayo"
g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/src/example_apps.cpp -o "$out/triangle-examples-host"
g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/src/boayo_input.cpp -o "$out/boayo-input-host"
g++ -std=c++17 -O1 -pthread -I"$native" -Iupdates/triangle-wm/src updates/triangle-wm/tests/check_ui_design.cpp -o "$out/check-ui-design"
cp updates/triangle-wm/config/apps.json "$out/catalog-test.json"
"$out/check-ui-design" "$out/catalog-test.json" | tee "$reports/design.log"
g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/tests/check_example_models.cpp -o "$out/check-example-models"
"$out/check-example-models" "$out"
g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/tests/check_editor_usability.cpp -o "$out/check-editor-usability"
"$out/check-editor-usability" "$out" | tee "$reports/editor.log"
g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/tests/check_retained_editor.cpp -o "$out/check-retained-editor"
"$out/check-retained-editor" "$out" | tee "$reports/retained-editor.log"
g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/tests/check_frame_damage.cpp -o "$out/check-frame-damage"
python3 updates/triangle-wm/tests/test_frame_damage.py "$out/triangle-boayo" "$out/check-frame-damage" | tee "$reports/frame-damage.log"
g++ -std=c++17 -O1 -Iupdates/triangle-wm/src updates/triangle-wm/tests/check_key_transport.cpp -o "$out/check-key-transport"
"$out/check-key-transport"
g++ -std=c++17 -O1 -DFIXED_TRIG_TABLES -I"$native" -Ivariants/l1-16k-dma3-lru-ram/software/bosio/include -I"$out" -DMARKER_ENGINE_HEADER="\"$out/src/triangle_wm.cpp\"" updates/triangle-wm/tests/check_large_controls.cpp "$out/src/fixed_reference.cpp" -o "$out/check-large-controls"
"$out/check-large-controls"
g++ -std=c++17 -O1 -DFIXED_TRIG_TABLES -I"$native" -Ivariants/l1-16k-dma3-lru-ram/software/bosio/include -I"$out" -DMARKER_ENGINE_HEADER="\"$out/src/triangle_wm.cpp\"" updates/triangle-wm/tests/check_control_cache.cpp "$out/src/fixed_reference.cpp" -o "$out/check-control-cache"
"$out/check-control-cache"
python3 updates/triangle-wm/tests/test_keyboard_navigation.py "$out/triangle-boayo" "$out/triangle-examples-host" "$out/boayo-input-host" | tee "$reports/tty.log"
for shape in tile rect; do
 TRIANGLE_WINDOW_SHAPE=$shape python3 updates/triangle-wm/tests/test_keyboard_controls.py "$out/triangle-boayo" | tee "$reports/window-controls-$shape.log"
done

gcc -shared -fPIC -O1 updates/triangle-wm/tests/spi_keyboard_fixture.c -ldl -o "$out/spi-keyboard-fixture.so"
python3 updates/triangle-wm/tests/test_spi_keyboard.py "$out/triangle-boayo" "$out/boayo-input-host" "$out/spi-keyboard-fixture.so" | tee "$reports/spi.log"
for mode in binary json;do TRIANGLE_WIRE=$mode python3 updates/triangle-wm/tests/test_app_events.py "$out/triangle-boayo";done
python3 updates/triangle-wm/tests/test_example_apps.py "$out/triangle-boayo" "$out/triangle-examples-host"
python3 updates/triangle-wm/tests/test_desktop_apps.py "$out/triangle-boayo" "$out/triangle-examples-host" "$repo/updates/triangle-wm/config/apps.json"
python3 updates/triangle-wm/tests/test_home_activation.py "$out/triangle-boayo" "$out/triangle-examples-host" | tee "$reports/home-activation.log"
python3 updates/triangle-wm/tests/test_gaze_focus.py "$out/triangle-boayo" | tee "$reports/gaze-focus.log"
echo KEYBOARD_NATIVE_VALIDATION_PASS
