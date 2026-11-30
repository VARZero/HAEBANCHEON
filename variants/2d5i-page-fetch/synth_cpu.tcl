# Vivado 2022.2: CPU-only synthesis, not board timing closure or a bitstream.
# vivado -mode batch -source synth_cpu.tcl -tclargs STAGED_ROOT OUTPUT_DIRECTORY
if {$argc != 2} { error "expected staged project and output directory" }
set root [file normalize [lindex $argv 0]]
set output [file normalize [lindex $argv 1]]
file mkdir $output
create_project -in_memory -part xc7a200tfbg484-2
set_property verilog_define SYNTHESIS [current_fileset]
set handle [open [file join $root soc bosio_sources.f] r]
set listing [split [read $handle] "\n"]
close $handle
foreach line $listing {
    set source [string trim $line]
    if {$source eq ""} { continue }
    read_verilog -sv [file join $root $source]
    if {$source eq "soc/rtl/gen3_cpu.sv"} { break }
}
synth_design -top gen3_cpu -part xc7a200tfbg484-2 -mode out_of_context -flatten_hierarchy rebuilt
create_clock -name cpu -period 20.000 [get_ports clk]
report_utilization -file [file join $output utilization.rpt]
report_timing_summary -file [file join $output timing.rpt]
write_checkpoint -force [file join $output cpu_synth.dcp]
puts "PASS CPU_ONLY_SYNTHESIS $output"
exit
