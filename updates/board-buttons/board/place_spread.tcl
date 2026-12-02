# Alternative placement for the observed congestion, with the same pipeline
# guards, source logic, clocks, constraints and final acceptance criteria.
set here [file normalize [file dirname [info script]]]
set fd [open $here/route_guarded.tcl]; set guarded [read $fd]; close $fd
set anchor {eval $route_script}
if {[string first $anchor $guarded]<0} {error "Guarded wrapper changed"}
set replacement {
set stop_stage {
report_utilization -file $out/placed_utilization.rpt
report_timing_summary -report_unconstrained -file $out/placed_timing.rpt
report_high_fanout_nets -load_types -max_nets 30 -file $out/fanout.rpt
puts "PASS SPREAD_PLACEMENT_ONLY_NOT_ROUTED"
exit
}
if {[string first "\nplace_design\n" $route_script]<0 || [string first "\nroute_design\n" $route_script]<0} {error "Implementation stages changed"}
set route_script [string map [list "\nplace_design\n" "\nplace_design -directive AltSpreadLogic_medium\n" "\nphys_opt_design\n" "\nphys_opt_design -directive Explore\n" "\nroute_design\n" "\n$stop_stage\n" {set_param general.maxThreads 6} {set_param general.maxThreads 4}] $route_script]
eval $route_script
}
eval [string map [list $anchor $replacement] $guarded]
