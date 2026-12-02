#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
project=${1:?usage: validate.sh STAGED_PROJECT}
project=$(realpath "$project")
cd "$project"
mkdir -p reports
verilator --binary --timing --assert -Wno-fatal -DBUTTON_NEW -j 2 --top-module tb_button_irq \
 --Mdir "$project/build-button-unit" soc/bosio/or_bo_axi_pkg.sv soc/rtl/uart8250_poll.sv \
 soc/bosio/gen3_axil_regs.sv soc/bosio/gen3_bosio_status.sv soc/bosio/or_storage_plic.sv \
 soc/tests/status_plic_top.sv soc/tests/tb_button_irq.sv > reports/button-unit-build.log 2>&1
"$project/build-button-unit/Vtb_button_irq" | tee reports/button-unit.log
bash "$here/validate_cpu.sh" "$project" l1
bash soc/tools/lint.sh | tee reports/button-soc-lint.log
echo PASS_SINGLE_BUTTON_IRQ_VALIDATION
