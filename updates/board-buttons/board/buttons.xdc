# PZ-A7200T-KFB / PZ-ARTIX7-PLATFORM V1.0: schematic sheets 2 and 11.
# KEY1..KEY5 = K2..K6; 4.7k pull-up to 3.3V, switch to GND, 100nF.
# Each input is active low. The independent SYS_nRST input stays unchanged.
set_property -dict {PACKAGE_PIN AB18 IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {buttons_n[0]}]
set_property -dict {PACKAGE_PIN Y18  IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {buttons_n[1]}]
set_property -dict {PACKAGE_PIN Y19  IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {buttons_n[2]}]
set_property -dict {PACKAGE_PIN U17  IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {buttons_n[3]}]
set_property -dict {PACKAGE_PIN U18  IOSTANDARD LVCMOS33 PULLUP TRUE} [get_ports {buttons_n[4]}]
