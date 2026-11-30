# Run only after Linux shutdown and a verified full flash backup.
if {[llength $argv]!=2} {error "Usage: image.mcs readback.bin"}
set image [file normalize [lindex $argv 0]]
set readback [file normalize [lindex $argv 1]]
if {![file exists $image]} {error "Missing flash image"}
if {[file exists $readback]} {error "Do not overwrite a previous readback"}
open_hw_manager
connect_hw_server -url localhost:3121
set targets [get_hw_targets -quiet */Digilent/210251249581]
if {[llength $targets]!=1} {error "Expected identified Digilent target"}
current_hw_target [lindex $targets 0]
open_hw_target
set devices [get_hw_devices -quiet]
if {[llength $devices]!=1} {error "Expected one FPGA"}
set dev [lindex $devices 0]
if {[get_property PART $dev] ne "xc7a200t"} {error "Unexpected FPGA"}
current_hw_device $dev
create_hw_cfgmem -hw_device $dev [lindex [get_cfgmem_parts {mx25l25673g-spi-x1_x2_x4}] 0]
set mem [get_property PROGRAM.HW_CFGMEM $dev]
set_property PROGRAM.ADDRESS_RANGE use_file $mem
set_property PROGRAM.FILES [list $image] $mem
set_property PROGRAM.PRM_FILE {} $mem
set_property PROGRAM.UNUSED_PIN_TERMINATION pull-none $mem
set_property PROGRAM.BLANK_CHECK 0 $mem
set_property PROGRAM.ERASE 1 $mem
set_property PROGRAM.CFG_PROGRAM 1 $mem
set_property PROGRAM.VERIFY 1 $mem
set_property PROGRAM.CHECKSUM 0 $mem
create_hw_bitstream -hw_device $dev [get_property PROGRAM.HW_CFGMEM_BITFILE $dev]
program_hw_devices $dev
refresh_hw_device $dev
puts "FLASH_PROGRAM_BEGIN_MS=[clock milliseconds]"
program_hw_cfgmem -hw_cfgmem $mem
puts "PASS FLASH_NATIVE_PROGRAM_VERIFY"
puts "FLASH_PROGRAM_END_MS=[clock milliseconds]"
readback_hw_cfgmem -all -format bin -file $readback $mem
if {[file size $readback]!=33554432} {error "Expected complete 32 MiB readback"}
puts "PASS FLASH_POST_PROGRAM_READBACK_32MIB"
close_hw_target
disconnect_hw_server
close_hw_manager
exit
