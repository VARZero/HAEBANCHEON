# Route a placed ECO checkpoint without another global placement/physopt pass.
# Completed routes are preserved; timing analysis and all final audits remain.
# Input must already contain the guarded DSP pipeline and the placed LUT copies.
set here [file normalize [file dirname [info script]]]
set fd [open $here/route_guarded.tcl]; set guarded [read $fd]; close $fd
set anchor {eval $route_script}
if {[string first $anchor $guarded]<0} {error "Guarded wrapper changed"}
set replacement {
set stage_start [string first "\nplace_design\n" $guarded_stages]
if {$stage_start<0} {error "Guarded implementation stages changed"}
set eco_stages [string range $guarded_stages 0 $stage_start]
append eco_stages {
check_pipeline_drc $out preeco
route_design -eco -preserve -timing_summary
}
if {[string first $guarded_stages $route_script]<0} {error "Guarded implementation block missing"}
set route_script [string map [list $guarded_stages $eco_stages {set_param general.maxThreads 6} {set_param general.maxThreads 2}] $route_script]
eval $route_script
}
eval [string map [list $anchor $replacement] $guarded]
