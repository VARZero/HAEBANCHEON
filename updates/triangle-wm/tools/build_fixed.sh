#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
out=${1:-/var/tmp/triangle-fixed-release}
cd "$repo"
native=updates/boayo-tilebatch-v14/software/boayo/native/src
uapi=variants/l1-16k-dma3-lru-ram/software/bosio/include
cross=/var/tmp/haebancheon-userland-validation/buildroot/host/bin/riscv32-buildroot-linux-musl-
mkdir -p "$out"
# All geometric constants are generated on the host; no floating startup geometry.
g++ -std=c++17 -O2 -I"$native" updates/triangle-wm/src/generate_geometry.cpp "$native/geometry.cpp" -o "$out/generate"
"$out/generate" > "$out/tile_geometry.hpp"
python3 updates/triangle-wm/tools/generate_neighbors.py "$native/fixed_geometry.inc" "$out/tile_neighbors.hpp"
g++ -std=c++17 -O2 -I"$native" updates/triangle-wm/tests/generate_primitive_init.cpp "$native/geometry.cpp" -o "$out/generate-init"
"$out/generate-init" > "$out/primitive_init.h"
g++ -std=c++17 -O2 -I"$native" -Iupdates/triangle-wm/src updates/triangle-wm/tests/generate_fixed_trig.cpp -o "$out/generate-trig"
"$out/generate-trig" > "$out/fixed_trig_table.hpp"
python3 updates/triangle-wm/tools/prepare_fixed.py "$out/src"
flags=(-DFIXED_TRIG_TABLES -std=c++17 -O2 -g -pthread -ffp-contract=off -static -march=rv32ima_zicsr_zifencei -mabi=ilp32)
includes=(-I"$native" -I"$uapi" -I"$out" -I"$out/src")
"${cross}g++" "${flags[@]}" "${includes[@]}" "$out/src/boayo_service.cpp" "$out/src/fixed_reference.cpp" -o "$out/triangle-boayo-fixed-debug"
"${cross}strip" -o "$out/triangle-boayo-fixed" "$out/triangle-boayo-fixed-debug"
"${cross}g++" "${flags[@]}" -s "${includes[@]}" "$out/src/boayo_app.cpp" -o "$out/triangle-app"
"${cross}g++" "${flags[@]}" -s "${includes[@]}" "$out/src/input_client.cpp" -o "$out/triangle-input"
"${cross}g++" "${flags[@]}" -s "${includes[@]}" updates/triangle-wm/src/example_apps.cpp -o "$out/triangle-examples"
"${cross}g++" "${flags[@]}" -s "${includes[@]}" updates/triangle-wm/src/boayo_input.cpp -o "$out/boayo-input"
"${cross}g++" "${flags[@]}" "${includes[@]}" -c updates/triangle-wm/tests/fixed_core_probe.cpp -o "$out/fixed-core.o"
"${cross}nm" -u "$out/fixed-core.o" > "$out/fixed-core-symbols.txt"
if grep -E '(__.*[ds]f[23]|sin|cos|atan|sqrt|pow)' "$out/fixed-core-symbols.txt"; then echo FLOAT_CORE_AUDIT_FAILED;exit 1;fi
sha256sum "$out/triangle-boayo-fixed" "$out/triangle-app" "$out/triangle-input" "$out/triangle-examples" "$out/boayo-input" > "$out/SHA256SUMS"
python3 - "$out" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);names=['triangle-boayo-fixed','triangle-app','triangle-input','triangle-examples','boayo-input']
data=dict(numeric='fixed-q24',wire='BWM1',preview='full-move-solid-resize',move_marker_cells=1024,fast_motion='PTR1-one-way-drain-bounded',demo_diagnostics='startup-only',resize_preview='solid-filled-direct-cached-trig-q13-coarse',window_colors='RGB332-256-independent-SB',ui_controls='28px-glyph-48px-hit',application_events='bounded-FIFO-wait-events',example_apps=['editor','settings','dashboard','launcher','control','terminal'],desktop_apps='catalog-launcher-pty-front-reset',runtime_priority={'wm':-10,'input':-5,'app':10},binaries={n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in names})
data['keyboard_navigation']='Home-launcher-spatial-focus-Enter-click';data['keyboard_transports']=['TTY-ANSI','evdev','ESP32-SPI-KBD1-20B'];data['navigation_retry']='source-session-sequence-dedup-32';data['keyboard_close_focus']='cached-active-mask-v16a';data['home_controls']='hidden-and-excluded-from-keyboard'
data['ui_design']='large-icons-ko-v17';data['ui_font']='Noto Sans KR derived resident 16px 1-bit; Hangul 11172 + compatibility jamo + ASCII; no runtime font engine';data['home_policy']='flock process lease + WM singleton window; Home recenters at current pose without changing view';data['home_refresh_seconds']=10
data['editor_usability']='v18: 2x body text; inverse body selection only; saved green / unsaved red; logical row/column; explicit app S/B';data['output_palette']='RGB888 scene palette; legacy SDK RBG corrected, neutral ramp retained'
data['editor_empty_selection_fix']=True;data['revision']='v18r1'
data['ui_design']='library-ko-v19';data['revision']='v19';data['library_design']='차분한 서재: equal app grid; neutral icon pads; warm memo; app-owned S41/B255; resident 10x18 ASCII document glyphs';data['document_font']='Noto Sans KR 18px 400 derived 10x18 cells; 95 ASCII glyphs; 3420 bitmap bytes; host-baked'
data.update(ui_design='library-readable-ko-v20',revision='v20',font_readability='Complete glyph extents; 2-bit coverage; native 32px headline subset; cached integer palette ramps',ui_font='Noto Sans KR 600; 11361 native 16px glyphs + 111 native 32px glyphs; 2-bit coverage; host-baked',document_font='Noto Sans KR 500; 95 ASCII 12x20 glyphs; 7600 bitmap bytes; host-baked',editor_usability='v20: 12x20 body; 14px cells / 23px lines; 22 columns / 6 rows; inverse body selection only; saved green / unsaved red; logical row/column; explicit app S/B',library_design='차분한 서재: equal app grid; neutral icon pads; warm memo; app-owned S41/B255; readable 16/32px UI and 12x20 document glyphs')
data.update(revision='v21',editor_publication='retained body; save-button damage hint; reversible 66-byte focus; word damage scan; bounded row merge; sparse displayed-state copy; moved IPC arguments',app_profile='BOAYO_APP_PROFILE=1: integer microsecond event/render/present stages')
data.update(revision='v22',window_activation='current-gaze default and atomic at_view_center; legacy WM app-view fallback; launcher context dismissed after first presentation; Home process/window reused; failed initialization leaves Home visible')
data.update(revision='v23',gaze_focus='view-center composed tile owner; foreground occlusion and padded background; keep last focus over empty scene; first enabled component on window switch; pointer capture respected; bounded event retry; no raise or geometry change')
data.update(revision='v24',gaze_focus='view-center composed tile owner; raise selected window; foreground occlusion and padded background; keep last focus over empty scene; component retained in same window; pointer capture respected; bounded event retry; no geometry change',gaze_raise='raise selected gaze window once; cached plans reused; stable overlap; empty background keeps order')
data.update(revision='v25',ui_control_cache='bounded unclipped glyph variants; geometry-keyed reuse across layout; latest content clip; exact native-divider screen coordinates')
data['home_launch_origin']='Home window center for launcher children; current gaze for direct launches or missing Home; explicit coordinates preserved'
data.update(revision='v26',window_policy='wm-managed-launch-placement-first-publication-Home',home_policy='WM singleton window; duplicate Home exits; Home recenters at current pose',window_activation='WM snapshots origin at launch; first full content publication hides Home; latest activation wins; failure preserves Home',home_launch_origin='WM launch context via peer credentials and process group; legacy default SDK uses Home snapshot; direct default uses gaze; explicit placement preserved')
data['launch_protocol']=['app_catalog','launch_app','launch_status','activate_window'];data['sdk_policy']='request-only; ABI 1 unchanged; legacy clients do not need rebuilding'
data['window_shapes']=['tile','rect'];data['window_shape_default']='tile';data['rectangular_ready_window']='experimental preserve-outside projector composition; tile splash and interaction previews retained; content rectangle excludes outer tile padding'
(p/'features.json').write_text(json.dumps(data,indent=2)+'\n')
PY
echo FIXED_BUILD_AND_INTEGER_CORE_AUDIT_PASS
CXX="${cross}g++" bash updates/triangle-wm/sdk/build.sh "$out/sdk"
