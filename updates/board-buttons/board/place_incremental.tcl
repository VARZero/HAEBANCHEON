# Current synthesized logic/constraints; old checkpoint is a physical hint only.
# Stop after guarded placement to inspect reuse/timing before another long route.
if {[llength $argv]!=3} {error "usage: optimized.dcp output reference_routed.dcp"}
set reference [file normalize [lindex $argv 2]]
if {![file exists $reference]} {error "Missing physical reference"}
set here [file normalize [file dirname [info script]]]
set fd [open $here/route_guarded.tcl];set guarded [read $fd];close $fd
set anchor {eval $route_script}
if {[string first $anchor $guarded]<0} {error "Guarded wrapper changed"}
set replacement {
set before_place {read_checkpoint -incremental -directive TimingClosure $reference
place_design
write_checkpoint -force $out/placed.dcp}
set place_anchor {place_design
write_checkpoint -force $out/placed.dcp}
if {[string first $place_anchor $route_script]<0} {error "Placement stage changed"}
set route_script [string map [list $place_anchor $before_place {set_param general.maxThreads 6} {set_param general.maxThreads 2}] $route_script]
set stop_stage {
report_incremental_reuse -file $out/incremental_reuse.rpt
report_utilization -file $out/placed_utilization.rpt
report_timing_summary -report_unconstrained -file $out/placed_timing.rpt
puts "PASS INCREMENTAL_PLACEMENT_ONLY_NOT_ROUTED"
exit
}
if {[string first "\nroute_design\n" $route_script]<0} {error "Route stage changed"}
set route_script [string map [list "\nroute_design\n" "\n$stop_stage\n"] $route_script]
eval $route_script
}
eval [string map [list $anchor $replacement] $guarded]
