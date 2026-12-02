# Preserve current logic, pipeline guards and timing constraints. Evaluate area
# optimization before investing in another placement. This is not a routed PASS.
set here [file normalize [file dirname [info script]]]
set fd [open $here/route_guarded.tcl]; set guarded [read $fd]; close $fd
set anchor {eval $route_script}
if {[string first $anchor $guarded]<0} {error "Guarded wrapper changed"}
set replacement {
set area_stage {
report_utilization -file $out/before_utilization.rpt
opt_design -directive ExploreArea
check_pipeline_drc $out area_optimized
report_utilization -file $out/area_utilization.rpt
report_timing_summary -file $out/area_timing.rpt
write_checkpoint -force $out/area_optimized.dcp
puts "PASS AREA_OPTIMIZATION_ONLY_NOT_PLACED"
exit
}
if {[string first "\nplace_design\n" $route_script]<0} {error "Placement stage changed"}
set route_script [string map [list "\nplace_design\n" "\n$area_stage\n" {set_param general.maxThreads 6} {set_param general.maxThreads 2}] $route_script]
eval $route_script
}
eval [string map [list $anchor $replacement] $guarded]
