# Reconfigure from stored SPI flash. Does not send a .bit file over JTAG.
# Use only after successful flash programming/readback and while Linux is off.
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
puts "FLASH_REBOOT_BEGIN_MS=[clock milliseconds]"
boot_hw_device $dev
after 5000
refresh_hw_device $dev
set done [get_property REGISTER.CONFIG_STATUS.BIT14_DONE_PIN $dev]
set crc [get_property REGISTER.CONFIG_STATUS.BIT00_CRC_ERROR $dev]
puts "CONFIG_DONE=$done"
puts "CRC_ERROR=$crc"
report_property -all $dev
if {$done!=1 || $crc!=0} {error "Flash configuration check failed"}
puts "PASS RECONFIGURED_FROM_SPI_FLASH_NO_JTAG_BITSTREAM"
close_hw_target
disconnect_hw_server
close_hw_manager
exit
