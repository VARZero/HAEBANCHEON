#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
out=${1:-/var/tmp/triangle-usability-v25/host}
clients=${2:-$out}
mkdir -p "$out/../validation"
exec > >(tee "$out/../validation/integration.log") 2>&1
native=updates/boayo-tilebatch-v14/software/boayo/native/src

if [[ $# -lt 2 ]]; then
  g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/src/example_apps.cpp -o "$clients/triangle-examples-host"
  g++ -std=c++17 -O1 -pthread -I"$native" updates/triangle-wm/src/boayo_input.cpp -o "$clients/boayo-input-host"
fi
g++ -std=c++17 -O1 -pthread -DFIXED_TRIG_TABLES -I"$native" -Ivariants/l1-16k-dma3-lru-ram/software/bosio/include -I"$out" -I"$out/src" "$out/src/boayo_service.cpp" "$out/src/fixed_reference.cpp" -o "$out/triangle-boayo"
python3 updates/triangle-wm/tests/test_keyboard_navigation.py "$out/triangle-boayo" "$clients/triangle-examples-host" "$clients/boayo-input-host"
python3 updates/triangle-wm/tests/test_home_activation.py "$out/triangle-boayo" "$clients/triangle-examples-host"
python3 updates/triangle-wm/tests/test_gaze_focus.py "$out/triangle-boayo"
echo CONTROL_INTEGRATION_VALIDATION_PASS
