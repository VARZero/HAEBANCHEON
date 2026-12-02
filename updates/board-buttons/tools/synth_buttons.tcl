# Unit synthesis and physical pin validation only; no board is opened/programmed.
if {[llength $argv]!=2} {error "usage: synth_buttons.tcl prepared_source output"}
set root [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
file mkdir $out
cd $out
set_param general.maxThreads 2
create_project -in_memory -part xc7a200tfbg484-2
foreach p {soc/bosio/or_bo_axi_pkg.sv soc/rtl/uart8250_poll.sv soc/bosio/gen3_axil_regs.sv soc/bosio/gen3_axi_buttons.sv} {
    read_verilog -sv $root/$p
}
synth_design -mode out_of_context -top gen3_axi_buttons -part xc7a200tfbg484-2
create_clock -name fabric -period 10.000 [get_ports clk]
read_xdc $root/soc/board/buttons.xdc
set pins {AB18 Y18 Y19 U17 U18}
set fd [open $out/button-pins.tsv w]
puts $fd "key\tport\tpackage_pin\tbank\tiostandard"
for {set i 0} {$i<5} {incr i} {
    set port [get_ports [format {buttons_n[%d]} $i]]
    set pin [get_property PACKAGE_PIN $port]
    if {$pin ne [lindex $pins $i] || [get_property IOSTANDARD $port] ne "LVCMOS33"} {error "Button pin mismatch"}
    set bank [get_property BANK [get_package_pins $pin]]
    if {$bank ne "14"} {error "Button pin outside documented fixed-3.3V bank 14"}
    puts $fd "KEY[expr {$i+1}]\t$port\t$pin\t$bank\t[get_property IOSTANDARD $port]"
}
close $fd
set meta [get_cells -hier -regexp {.*sync_meta_reg.*}]
set middle [get_cells -hier -regexp {.*sync_middle_reg.*}]
set final [get_cells -hier -regexp {.*sync_level_reg.*}]
if {[llength $meta]!=5 || [llength $middle]!=5 || [llength $final]!=5} {error "Missing 15 input synchronizer registers"}
foreach cell [concat $meta $middle $final] {
    if {![get_property ASYNC_REG $cell]} {error "Missing ASYNC_REG on $cell"}
}
set_false_path -from [get_ports {buttons_n[*]}] -to [get_pins -of_objects $meta -filter {REF_PIN_NAME == D}]
report_utilization -file $out/utilization.rpt
report_cdc -details -no_waiver -file $out/cdc.rpt
report_timing_summary -report_unconstrained -file $out/timing.rpt
write_checkpoint -force $out/buttons-synth.dcp
puts "PASS_BUTTON_SYNTHESIS_AND_PINS synchronizer_flops=15 pins=5"
close_project
