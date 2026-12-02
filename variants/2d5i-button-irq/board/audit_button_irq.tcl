# Structural checks apply to both synthesis and the final routed checkpoint.
set button_port [get_ports button_n]
if {[llength $button_port]!=1 || [get_property PACKAGE_PIN $button_port] ne "AB18" ||
    [get_property IOSTANDARD $button_port] ne "LVCMOS33"} {error "Button pin mismatch"}
if {[get_property BANK [get_package_pins AB18]] ne "14"} {error "Button bank mismatch"}
set chain {}
set fabric_clock [get_clocks -of_objects [get_pins ddr/ui_clk]]
foreach name {button_meta_reg button_middle_reg button_level_reg} {
    set cell [get_cells -hier -filter "NAME == system/status/$name"]
    if {[llength $cell]!=1 || ![get_property ASYNC_REG $cell]} {error "Button synchronizer missing/unpreserved: $name"}
    set clock [get_clocks -of_objects [get_pins -of_objects $cell -filter {REF_PIN_NAME == C}]]
    if {$clock ne $fabric_clock} {error "Button clock mismatch: $cell"}
    lappend chain $cell
}
set starts [list $button_port [get_pins [lindex $chain 0]/Q] [get_pins [lindex $chain 1]/Q]]
for {set i 0} {$i<3} {incr i} {
    set ends [all_fanout -flat -endpoints_only -from [lindex $starts $i]]
    set expected [get_pins [lindex $chain $i]/D]
    if {[llength $ends]!=1 || $ends ne $expected} {error "Unexpected button synchronizer fanout: $ends"}
}
set fd [open $out/button_irq_audit.tsv w]
puts $fd "pin\tbank\tsynchronizer\tclock"
foreach cell $chain {puts $fd "AB18\t14\t$cell\t$fabric_clock"}
close $fd
puts "PASS BUTTON_IRQ_PIN_AND_SYNCHRONIZERS pin=AB18 synchronizer_flops=3"
