if {[llength $argv]!=3} {error "usage: baseline_project button_project output"}
set baseline [file normalize [lindex $argv 0]]
set candidate [file normalize [lindex $argv 1]]
set output [file normalize [lindex $argv 2]]
file mkdir $output
cd $output
set_param general.maxThreads 2
foreach name {baseline candidate} {
    set root [expr {$name eq "baseline" ? $baseline : $candidate}]
    create_project -in_memory -part xc7a200tfbg484-2
    if {$name eq "candidate"} {set_property verilog_define BUTTON_NEW [current_fileset]}
    foreach relative {soc/bosio/or_bo_axi_pkg.sv soc/rtl/uart8250_poll.sv soc/bosio/gen3_axil_regs.sv soc/bosio/gen3_bosio_status.sv soc/bosio/or_storage_plic.sv} {
        read_verilog -sv $root/$relative
    }
    read_verilog -sv $candidate/soc/tests/status_plic_top.sv
    synth_design -mode out_of_context -top status_plic_top -part xc7a200tfbg484-2
    create_clock -name fabric -period 10 [get_ports clk]
    if {$name eq "candidate"} {
        set first [get_cells -hier -filter {NAME == status/button_meta_reg}]
        if {[llength $first]!=1} {error "Missing GPI synchronizer"}
        set_false_path -from [get_ports button_n] -to [get_pins -of_objects $first -filter {REF_PIN_NAME == D}]
    }
    report_utilization -file $output/${name}_utilization.rpt
    report_utilization -hierarchical -file $output/${name}_hierarchy.rpt
    report_timing_summary -file $output/${name}_timing.rpt
    write_checkpoint -force $output/${name}.dcp
    close_project
}
puts "PASS BUTTON_STATUS_PLIC_SYNTH_COMPARISON"
