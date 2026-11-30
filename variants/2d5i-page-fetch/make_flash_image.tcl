# Boot settings match this board's previously verified MX25L25673G image.
# Only configuration properties change; no implementation stage is rerun.
if {[llength $argv]!=3} {error "Usage: routed.dcp flash.bit output.mcs"}
set checkpoint [file normalize [lindex $argv 0]]
set bit [file normalize [lindex $argv 1]]
set mcs [file normalize [lindex $argv 2]]
open_checkpoint $checkpoint
if {[get_property PART [current_design]] ne "xc7a200tfbg484-2"} {error "Unexpected FPGA part"}
set setup [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
set hold [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
if {$setup<0 || $hold<0} {error "Input checkpoint timing failed"}
puts "FLASH_SOURCE_TIMING setup=$setup hold=$hold"
set_property BITSTREAM.CONFIG.SPI_BUSWIDTH 1 [current_design]
set_property BITSTREAM.CONFIG.SPI_32BIT_ADDR Yes [current_design]
puts "FLASH_BOOT_SPI_BUSWIDTH=[get_property BITSTREAM.CONFIG.SPI_BUSWIDTH [current_design]]"
puts "FLASH_BOOT_SPI_32BIT_ADDR=[get_property BITSTREAM.CONFIG.SPI_32BIT_ADDR [current_design]]"
write_bitstream $bit
write_cfgmem -format mcs -interface SPIx1 -size 32 -loadbit [list up 0x00000000 $bit] -file $mcs
puts "PASS FLASH_IMAGE_FROM_ACCEPTED_2D5I_ROUTE"
close_design
exit
