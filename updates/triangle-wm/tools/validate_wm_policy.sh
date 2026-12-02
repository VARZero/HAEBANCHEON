#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$repo"
out=${1:-/var/tmp/triangle-wm-policy-v26}
mkdir -p "$out/validation"
out=$(realpath "$out")
exec > >(tee "$out/validation/native.log") 2>&1
# Existing UI, keyboard, PTY, gaze and partial-publication regressions.
TRIANGLE_CONSTANTS_DIR="$out/userland" TRIANGLE_REPORTS_DIR="$out/keyboard-reports" \
 bash updates/triangle-wm/tools/validate_keyboard.sh "$out/host"
python3 updates/triangle-wm/tools/freeze_policy_clients.py "$out/frozen"
python3 updates/triangle-wm/tests/test_wm_launch_policy.py \
 "$out/host/triangle-boayo" "$out/host/triangle-examples-host" \
 "$out/frozen/triangle-examples-host" "$out/frozen/sdk"
bash updates/triangle-wm/sdk/validate.sh "$out/host/triangle-boayo" "$out/sdk-host"
echo WM_POLICY_NATIVE_VALIDATION_PASS
