# Refine the remaining negative timing paths from a fully routed checkpoint.
# No resynthesis/placement, RTL, clock or acceptance-criteria changes.
set here [file normalize [file dirname [info script]]]
set fd [open $here/route_board.tcl];set script [read $fd];close $fd
set stages {place_design
phys_opt_design
route_design}
if {[string first $stages $script]<0} {error "Base route stages changed"}
set script [string map [list $stages {route_design -directive Explore -tns_cleanup}] $script]
eval $script
