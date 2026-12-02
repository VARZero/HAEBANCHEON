# Execute on the final routed full-board design, before write_bitstream.
set expected_pins {AB18 Y18 Y19 U17 U18}
set fabric_clock [get_clocks -of_objects [get_pins ddr/ui_clk]]
if {[llength $fabric_clock]!=1} {error "Missing button fabric clock"}
set fd [open $out/button_pins_routed.tsv w]
puts $fd "key\tport\tpackage_pin\tbank\tfirst_stage\tclock"
for {set i 0} {$i<5} {incr i} {
    set port [get_ports [format {buttons_n[%d]} $i]]
    if {[llength $port]!=1 || [get_property DIRECTION $port] ne "IN"} {error "Missing button input $i"}
    set pin [get_property PACKAGE_PIN $port]
    if {$pin ne [lindex $expected_pins $i] || [get_property IOSTANDARD $port] ne "LVCMOS33"} {error "Wrong button pad $i"}
    set bank [get_property BANK [get_package_pins $pin]]
    if {$bank ne "14"} {error "Wrong button bank $i"}
    set ends [all_fanout -flat -endpoints_only -from $port]
    if {[llength $ends]!=1} {error "Button $i must reach exactly one first-stage register: $ends"}
    set meta [get_cells -of_objects $ends]
    set expected_meta [format {buttons/sync_meta_reg\[%d\]$} $i]
    if {![get_property ASYNC_REG $meta] || ![regexp $expected_meta $meta]} {error "Wrong first synchronizer for button $i: $meta"}
    set clk [get_clocks -of_objects [get_pins -of_objects $meta -filter {REF_PIN_NAME == C}]]
    if {$clk ne $fabric_clock} {error "Button first-stage clock differs from fabric"}
    puts $fd "KEY[expr {$i+1}]\t$port\t$pin\t$bank\t$meta\t$clk"
}
close $fd
foreach stage {sync_meta sync_middle sync_level} {
    set cells [get_cells -hier -regexp ".*buttons/${stage}_reg.*"]
    if {[llength $cells]!=5} {error "Missing five registers in $stage"}
    foreach cell $cells {
        if {![get_property ASYNC_REG $cell]} {error "Missing synchronizer attribute: $cell"}
        set clock [get_clocks -of_objects [get_pins -of_objects $cell -filter {REF_PIN_NAME == C}]]
        if {$clock ne $fabric_clock} {error "Unexpected synchronizer clock"}
    }
}
set fd [open $out/button_sync_timing.tsv w]
puts $fd "source_stage\tdestination_stage\tmin_setup_slack\tmin_hold_slack"
foreach pair {{sync_meta sync_middle} {sync_middle sync_level}} {
    lassign $pair first second
    set from [get_cells -hier -regexp ".*buttons/${first}_reg.*"]
    set to [get_cells -hier -regexp ".*buttons/${second}_reg.*"]
    set max_paths [get_timing_paths -from $from -to $to -delay_type max -max_paths 5]
    set min_paths [get_timing_paths -from $from -to $to -delay_type min -max_paths 5]
    if {[llength $max_paths]!=5 || [llength $min_paths]!=5} {error "Missing timed button synchronizer paths"}
    foreach path [concat $max_paths $min_paths] {
        if {[get_property SLACK $path]<0} {error "Button synchronizer timing failed"}
    }
    puts $fd "$first\t$second\t[get_property SLACK [lindex $max_paths 0]]\t[get_property SLACK [lindex $min_paths 0]]"
}
close $fd
puts "PASS_BUTTON_ROUTED_PINS_AND_SYNCHRONIZERS pins=5 stages=3"
