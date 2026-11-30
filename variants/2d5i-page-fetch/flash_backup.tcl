# Linux must be cleanly powered off before loading the SPI access helper.
# This script reads the entire flash; it never calls program_hw_cfgmem.
if {[llength $argv]!=1} {error "Usage: backup.bin"}
set backup [file normalize [lindex $argv 0]]
if {[file exists $backup]} {error "Do not overwrite an existing flash backup"}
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
set parts [get_cfgmem_parts {mx25l25673g-spi-x1_x2_x4}]
if {![llength $parts]} {error "Required Macronix flash definition missing"}
create_hw_cfgmem -hw_device $dev [lindex $parts 0]
set mem [get_property PROGRAM.HW_CFGMEM $dev]
foreach property {PROGRAM.ERASE PROGRAM.BLANK_CHECK PROGRAM.CFG_PROGRAM PROGRAM.VERIFY PROGRAM.CHECKSUM} {
    set_property $property 0 $mem
}
set_property PROGRAM.UNUSED_PIN_TERMINATION pull-none $mem
create_hw_bitstream -hw_device $dev [get_property PROGRAM.HW_CFGMEM_BITFILE $dev]
program_hw_devices $dev
refresh_hw_device $dev
puts "FLASH_BACKUP_BEGIN_MS=[clock milliseconds]"
readback_hw_cfgmem -all -format bin -file $backup $mem
if {[file size $backup]!=33554432} {error "Expected a complete 32 MiB raw backup"}
puts "FLASH_BACKUP_END_MS=[clock milliseconds]"
puts "PASS FLASH_BACKUP_32MIB_NO_ERASE_NO_PROGRAM"
close_hw_target
disconnect_hw_server
close_hw_manager
exit
