# KEY1/K2, bank 14, board pull-up: released=1, pressed=0.
set_property PACKAGE_PIN AB18 [get_ports button_n]
set_property IOSTANDARD LVCMOS33 [get_ports button_n]
# Only the asynchronous pad -> first synchronizer D is exempt.
set button_first [get_cells -hier -filter {NAME == system/status/button_meta_reg}]
set_false_path -from [get_ports button_n] -to [get_pins -of_objects $button_first -filter {REF_PIN_NAME == D}]
