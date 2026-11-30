#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
build=${BUILD_ROOT:-/var/tmp/oryukdo-2d5i}
mkdir -p "$build/results"
python3 "$here/stage.py" "$build/project"
python3 "$here/stage.py" "$build/reference" --baseline
for configuration in candidate reference; do
    project="$build/project"; flags=()
    if [[ "$configuration" == reference ]]; then project="$build/reference"; flags=(-DREFERENCE -CFLAGS -DREFERENCE); fi
    verilator --cc --exe --build --assert --no-timing -j 2 -Wno-TIMESCALEMOD \
        "${flags[@]}" --top-module tb_fetch --Mdir "$build/fetch-$configuration" \
        "$project/soc/rtl/rv32_sv32.sv" "$project/soc/rtl/rv32_fetch_mmu.sv" \
        "$here/tests/tb_fetch.sv" "$here/tests/sim_fetch.cpp" \
        > "$build/results/fetch-$configuration-build.log" 2>&1
    for seed in 1 7 23; do
        if [[ "$configuration" == candidate ]]; then
            "$build/fetch-$configuration/Vtb_fetch" test "$seed" | tee "$build/results/fetch-seed$seed.log"
        fi
        "$build/fetch-$configuration/Vtb_fetch" perf "$seed" | tee "$build/results/perf-$configuration-seed$seed.log"
    done
done
