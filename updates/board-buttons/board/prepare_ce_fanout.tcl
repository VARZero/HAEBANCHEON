# The measured routed critical path was sync[1] -> p_374_in -> p_347_out
# -> cfg_bank[5].word_write[9].shadow[99][29]/CE, with 8.886ns wire delay.
# Replicate only the two downstream combinational LUT drivers after placement.
# Do not duplicate or alter synchronizer registers, clocks or pipeline stages.
if {[llength $argv]!=2} {error "usage: placed.dcp output"}
set_param general.maxThreads 2
set input [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
file mkdir $out
open_checkpoint $input
set targets {}
set fd [open $out/targets_before.tsv w]
puts $fd "net\tloads\tdriver\ttype"
foreach leaf {p_374_in p_347_out} {
    set name system/bosio/output0/u_projector/$leaf
    set net [get_nets -hier -filter [format {NAME == "%s"} $name]]
    if {[llength $net]!=1} {error "Missing measured CE path net $name"}
    set driver [get_cells -of_objects [get_pins -leaf -of_objects $net -filter {DIRECTION == OUT}]]
    set loads [get_pins -leaf -of_objects $net -filter {DIRECTION == IN}]
    if {[llength $driver]!=1 || ![string match LUT* [get_property REF_NAME $driver]] || [string is true -strict [get_property DONT_TOUCH $driver]] || [llength $loads]<8} {error "Unexpected measured CE path driver/load: $name $driver"}
    puts $fd "$net\t[llength $loads]\t$driver\t[get_property REF_NAME $driver]"
    set_property FORCE_MAX_FANOUT 4 $net
    lappend targets $net
}
close $fd
set before [llength [get_cells -hier]]
phys_opt_design -force_replication_on_nets $targets
set added [expr {[llength [get_cells -hier]]-$before}]
if {$added<1} {error "Measured CE drivers were not replicated"}
report_utilization -file $out/utilization.rpt
report_timing_summary -file $out/timing.rpt
report_drc -no_waivers -file $out/drc.rpt
set fd [open $out/drc.rpt];set drc [read $fd];close $fd
if {[regexp -line {^[A-Z0-9-]+#[0-9]+ (Error|Critical Warning)} $drc] || [regexp -line {^(NSTD-1|UCIO-1|DPIP-1|DPOP-1|DPOP-2|REQP-1839|REQP-1840|RBOR-1)#[0-9]+} $drc]} {error "User logic/pin DRC after CE fanout optimization"}
write_checkpoint -force $out/fanout_optimized.dcp
puts "PASS CE_FANOUT_ONLY_NOT_ROUTED added_cells=$added"
close_design
exit
