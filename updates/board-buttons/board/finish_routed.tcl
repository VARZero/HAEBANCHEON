# Continue physical optimization of an already fully routed checkpoint. Keep
# the standard reports, routed audits and setup/hold gate before bit generation.
set here [file normalize [file dirname [info script]]]
set fd [open $here/route_board.tcl]; set script [read $fd]; close $fd
set stages {place_design
phys_opt_design
route_design
write_checkpoint -force $out/routed_initial.dcp}
if {[string first $stages $script]<0} {error "Base route stages changed"}
set script [string map [list $stages {write_checkpoint -force $out/routed_initial.dcp}] $script]
eval $script
