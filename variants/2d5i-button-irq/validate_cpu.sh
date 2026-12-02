#!/usr/bin/env bash
set -euo pipefail
out=${1:?usage: validate_cpu.sh STAGED_PROJECT [direct|l1]}
mode=${2:-direct}
case "$mode" in direct) suffix=;;l1) suffix=-l1;;*) echo "unsupported CPU test mode: $mode" >&2;exit 2;;esac
probe_name=button-irq-cpu${suffix}
defines=()
if [[ "$mode" == l1 ]];then defines+=(-DBUTTON_TEST_L1);fi
cd "$out"
cross=/var/tmp/haebancheon-userland-validation/buildroot/host/bin/riscv32-buildroot-linux-musl-
mkdir -p reports
"${cross}gcc" -march=rv32ima_zicsr_zifencei -mabi=ilp32 -nostdlib -nostartfiles -static -Wl,--no-relax,-Ttext=0x80000000,-e,_start soc/tests/button_cpu.S -o "reports/${probe_name}.elf"
"${cross}objcopy" -O binary -j .text "reports/${probe_name}.elf" "reports/${probe_name}.bin"
python3 - "$probe_name" "$mode" <<'PY'
from pathlib import Path
import sys
name,mode=sys.argv[1:]
b=Path(f'reports/{name}.bin').read_bytes();b+=b'\0'*(-len(b)%4)
Path(f'reports/{name}.hex').write_text(''.join(f'{int.from_bytes(b[i:i+4],"little"):08x}\n' for i in range(0,len(b),4)))
# Compile the actual CPU and physical address decoder, without video/projection IP.
lines=Path('soc/bosio_sources.f').read_text().splitlines();names=lines[:lines.index('soc/rtl/gen3_soc.sv')+1]
names+=['soc/bosio/or_bo_axi_pkg.sv','soc/bosio/or_bo_cpu_axi.sv','soc/bosio/or_bo_axi_fabric.sv','soc/bosio/gen3_axil_regs.sv','soc/bosio/gen3_bosio_status.sv','soc/bosio/or_storage_plic.sv','soc/tests/axi_ram_model.sv','soc/tests/axi_lite_test_slave.sv','soc/tests/tb_button_cpu.sv']
if mode=='l1':names+=['soc/bosio/or_l1_cache.sv','soc/bosio/or_l1_cpu.sv']
Path(f'reports/{name}.f').write_text('\n'.join(dict.fromkeys(names))+'\n')
PY
verilator --binary --timing --assert -Wno-fatal -j "${BUTTON_CPU_JOBS:-2}" "${defines[@]}" --top-module tb_button_cpu --Mdir "$out/build-${probe_name}" -f "reports/${probe_name}.f" > "reports/${probe_name}-build.log" 2>&1
"$out/build-${probe_name}/Vtb_button_cpu" "+image=reports/${probe_name}.hex" | tee "reports/${probe_name}-test.log"
if [[ "$mode" == l1 ]];then
 grep -q '^PASS_BUTTON_IRQ_RV32_L1_CPU ' "reports/${probe_name}-test.log"
else
 grep -q '^PASS_BUTTON_IRQ_RV32_CPU ' "reports/${probe_name}-test.log"
fi
