#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
out=${1:-/var/tmp/haebancheon-board-buttons}
python3 "$repo/updates/board-buttons/tools/prepare.py" --output "$out"
cd "$out"
mkdir -p reports
verilator --version > reports/verilator-version.txt
verilator --binary --timing --assert -Wno-fatal -j 2 --top-module tb_buttons --Mdir "$out/build-buttons" \
 soc/bosio/or_bo_axi_pkg.sv soc/bosio/gen3_axil_regs.sv soc/rtl/uart8250_poll.sv soc/bosio/gen3_axi_buttons.sv \
 soc/bosio/or_bo_axi_fabric.sv soc/bosio/or_storage_plic.sv soc/tests/axi_ram_model.sv \
 soc/tests/axi_lite_test_slave.sv soc/tests/tb_buttons.sv > reports/buttons-build.log 2>&1
"$out/build-buttons/Vtb_buttons" | tee reports/buttons-test.log
source soc/tools/xpm_verilator.sh
verilator "${XPM_ARGS[@]}" --lint-only --no-timing --unroll-count 512 --assert -Wno-fatal \
 --top-module gen3_bosio_soc -f soc/bosio_sources.f > reports/soc-lint.log 2>&1
if grep -E '%(Error|Warning-(LATCH|MULTIDRIVEN|UNOPTFLAT))' reports/soc-lint.log;then exit 1;fi
echo PASS_BUTTON_FULL_SOC_LINT
bash soc/tools/test_fabric.sh > reports/fabric-test.log 2>&1
cat reports/fabric-test.log
bash "$repo/updates/board-buttons/tools/validate_cpu.sh" "$out"
bash "$repo/updates/board-buttons/tools/validate_cpu.sh" "$out" l1
echo PASS_BUTTON_VALIDATION
