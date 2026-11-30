set input [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
file mkdir $out
set_param general.maxThreads 2
open_checkpoint $input
set fd [open $out/connectivity.txt w]
foreach net [get_nets -hier -regexp {system/bosio/output0/u_projector/.*E.*}] {
    set loads [get_pins -leaf -of_objects $net -filter {DIRECTION == IN}]
    set drivers [get_pins -leaf -of_objects $net -filter {DIRECTION == OUT}]
    if {[llength $loads] < 16 && ![string equal $net {system/bosio/output0/u_projector/E[0]}]} {continue}
    puts $fd "net=$net loads=[llength $loads] drivers=$drivers"
}
close $fd
report_high_fanout_nets -load_types -max_nets 40 -file $out/fanout.rpt
report_timing -max_paths 10 -file $out/setup.rpt
report_timing_summary -file $out/timing.rpt
puts "PASS FANOUT_INSPECTION"
close_design
exit
