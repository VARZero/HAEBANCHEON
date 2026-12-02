# Reuse this exact button-equipped design's completed routing after measured
# post-place fanout replication. Keep all guards, clocks and final audits.
if {[llength $argv]!=3} {error "usage: replicated_placed.dcp output current_routed_reference.dcp"}
set reference [file normalize [lindex $argv 2]]
if {![file exists $reference]} {error "Missing current-design physical reference"}
set here [file normalize [file dirname [info script]]]
set fd [open $here/route_guarded.tcl];set guarded [read $fd];close $fd
set anchor {eval $route_script}
if {[string first $anchor $guarded]<0} {error "Guarded wrapper changed"}
set replacement {
set before_place {read_checkpoint -incremental -directive TimingClosure $reference
report_incremental_reuse -file $out/reuse_before_place.rpt
place_design
report_incremental_reuse -file $out/reuse_after_place.rpt
write_checkpoint -force $out/placed.dcp}
set place_anchor {place_design
write_checkpoint -force $out/placed.dcp}
if {[string first $place_anchor $route_script]<0 || [string first "\nroute_design\n" $route_script]<0} {error "Implementation stages changed"}
set route_script [string map [list $place_anchor $before_place "\nroute_design\n" "\nroute_design -directive Explore -tns_cleanup\n" {set_param general.maxThreads 6} {set_param general.maxThreads 2}] $route_script]
eval $route_script
}
eval [string map [list $anchor $replacement] $guarded]
