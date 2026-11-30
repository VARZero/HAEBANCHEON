# The new synthesis maps the 3840-load output enable to a different net.
# Keep every connectivity/type/DRC guard and the original replication policy.
if {[llength $argv]!=3} {error "Usage: placed.dcp output_directory staged_board_directory"}
set board [file normalize [lindex $argv 2]]
set argv [lrange $argv 0 1]
set fd [open $board/prepare_output_fanout.tcl]
set script [read $fd]
close $fd
set old {set target_name {system/bosio/output0/u_projector/E[0]}}
set observed {set target_name {system/bosio/output0/u_display_transform/v1_reg_17[0]}}
if {[string first $old $script]<0} {error "Original targeted fanout script changed"}
eval [string map [list $old $observed] $script]
