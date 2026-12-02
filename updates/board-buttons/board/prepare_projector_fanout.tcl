# Only the measured projector control/data nets. Replicate combinational LUT
# drivers after placement; no pipeline, RTL, clock or timing-exception changes.
if {[llength $argv]!=2} {error "usage: placed.dcp output"}
set_param general.maxThreads 2
set input [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
file mkdir $out
open_checkpoint $input
set targets {}
set fd [open $out/targets_before.tsv w]
puts $fd "net\tloads\tdriver\taction"
foreach leaf {
    {E[0]} frame_start running_reg_1 running_reg_2 running_reg_3
    {dda[58].row[58][0]_i_1_n_3} {dda[58].cur[58][31]_i_5_n_3}
    {dda[22].cur[22][31]_i_2_n_3} {dda[24].cur[24][6]_i_2_n_3}
    {dda[58].row[58][0]_i_11_n_3}
} {
    set name system/bosio/output0/u_projector/$leaf
    set net [get_nets -quiet -hier -filter [format {NAME == "%s"} $name]]
    if {[llength $net]==0} {puts $fd "$name\t0\t-\tnot_present_in_this_placement";continue}
    if {[llength $net]!=1} {error "Ambiguous measured net $name"}
    set loads [get_pins -leaf -of_objects $net -filter {DIRECTION == IN}]
    set driver [get_cells -of_objects [get_pins -leaf -of_objects $net -filter {DIRECTION == OUT}]]
    if {[llength $loads]<512} {puts $fd "$net\t[llength $loads]\t$driver\talready_below_threshold";continue}
    if {[llength $driver]!=1 || ![string match LUT* [get_property REF_NAME $driver]]} {error "Unexpected measured net driver: $net $driver"}
    puts $fd "$net\t[llength $loads]\t$driver\treplicate_to_128_physical_loads"
    set_property FORCE_MAX_FANOUT 128 $net
    lappend targets $net
}
close $fd
if {[llength $targets]>0} {phys_opt_design -force_replication_on_nets $targets}
report_high_fanout_nets -load_types -max_nets 40 -file $out/fanout.rpt
report_utilization -file $out/utilization.rpt
report_timing_summary -file $out/timing.rpt
report_drc -no_waivers -file $out/drc.rpt
set fd [open $out/drc.rpt];set drc [read $fd];close $fd
if {[regexp -line {^[A-Z0-9-]+#[0-9]+ (Error|Critical Warning)} $drc] || [regexp -line {^(NSTD-1|UCIO-1|DPIP-1|DPOP-1|DPOP-2|REQP-1839|REQP-1840|RBOR-1)#[0-9]+} $drc]} {error "User logic/pin DRC after measured fanout optimization"}
write_checkpoint -force $out/fanout_optimized.dcp
puts "PASS PROJECTOR_FANOUT_ONLY_NOT_ROUTED targets=[llength $targets]"
close_design
exit
