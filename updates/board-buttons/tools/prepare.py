"""검증된 L1-16K/DMA3 RTL은 보존하고 버튼 개발본을 별도 디렉터리에 구성한다."""
import argparse,hashlib,json,shutil
from pathlib import Path

here=Path(__file__).resolve().parents[1];repo=here.parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
base=repo/'variants/l1-16k-dma3-lru-ram';out=args.output.resolve()
assert out!=repo and not out.is_relative_to(repo),'저장소 밖의 별도 빌드 경로를 사용하세요'
out.mkdir(parents=True,exist_ok=True)
for directory in ['gen2','rtl','soc']:
 shutil.copytree(base/directory,out/directory,dirs_exist_ok=True,ignore=shutil.ignore_patterns('reports','logs','coldboot','*.dcp','*.bit','*.gen','*.runs','.Xil'))
changes={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def patch(name,old,new):
 p=out/name;s=p.read_text(encoding='utf-8');assert s.count(old)==1,(name,old)
 if name not in changes:changes[name]={'baseline_sha256':sha(base/name)}
 p.write_text(s.replace(old,new),encoding='utf-8',newline='\n');changes[name]['sha256']=sha(p)
def install(source,name):
 p=out/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(here/source,p);changes[name]={'baseline_sha256':None,'sha256':sha(p)}
install('soc/gen3_axi_buttons.sv','soc/bosio/gen3_axi_buttons.sv')
install('board/buttons.xdc','soc/board/buttons.xdc')
install('board/audit_buttons.tcl','soc/board/audit_buttons.tcl')
install('board/place_incremental.tcl','soc/board/place_incremental.tcl')
install('board/opt_area.tcl','soc/board/opt_area.tcl')
install('board/place_spread.tcl','soc/board/place_spread.tcl')
install('board/finish_routed.tcl','soc/board/finish_routed.tcl')
install('board/prepare_projector_fanout.tcl','soc/board/prepare_projector_fanout.tcl')
install('board/route_spread_from_placed.tcl','soc/board/route_spread_from_placed.tcl')
install('board/route_current_incremental.tcl','soc/board/route_current_incremental.tcl')
install('board/refine_routed_timing.tcl','soc/board/refine_routed_timing.tcl')
install('board/prepare_ce_fanout.tcl','soc/board/prepare_ce_fanout.tcl')
install('board/route_eco_preserved.tcl','soc/board/route_eco_preserved.tcl')
install('tests/tb_buttons.sv','soc/tests/tb_buttons.sv')
install('tests/tb_buttons_cpu.sv','soc/tests/tb_buttons_cpu.sv')
install('tests/buttons_cpu.S','soc/tests/buttons_cpu.S')
patch('soc/bosio_sources.f','soc/bosio/gen3_axi_i2c.sv','soc/bosio/gen3_axi_i2c.sv\nsoc/bosio/gen3_axi_buttons.sv')
patch('soc/bosio/or_bo_axi_pkg.sv','LITE_PORTS=12','LITE_PORTS=13')
patch('soc/bosio/or_bo_axi_pkg.sv',"        if(address>=64'h1000b000", "        if(address>=64'h1000c000 && address<64'h1000c028) return 12;\n        if(address>=64'h1000b000")
patch('soc/rtl/gen3_soc.sv',"        (mem_address>=32'h10008000", "        (mem_address>=32'h1000c000 && mem_address<32'h1000c028) ||\n        (mem_address>=32'h10008000")
patch('soc/bosio/gen3_bosio_soc.sv','    input wire gp_uart_rx,','    input wire [4:0] buttons_n,\n    input wire gp_uart_rx,')
patch('soc/bosio/gen3_bosio_soc.sv','    wire [1:0] projection_irq;','    wire button_irq;\n    gen3_axi_buttons buttons(.clk(fabric_clk),.reset_n(fabric_reset_n),.buttons_n,\n      .req(lite[12]),.rsp(lite_rsp[12]),.irq(button_irq));\n    wire [1:0] projection_irq;')
patch('soc/bosio/gen3_bosio_soc.sv','.SOURCES(6)','.SOURCES(7)')
patch('soc/bosio/gen3_bosio_soc.sv','.sources({projection_irq,','.sources({button_irq,projection_irq,')
patch('soc/board/gen3_kfb_bosio.sv',' input wire gp_uart_rx,',' input wire [4:0] buttons_n,\n input wire gp_uart_rx,')
patch('soc/board/gen3_kfb_bosio.sv','  .gp_uart_rx,.gp_uart_tx,','  .buttons_n,.gp_uart_rx,.gp_uart_tx,')
patch('soc/board/build_board.tcl','{kfb.xdc sd.xdc peripherals.xdc}','{kfb.xdc sd.xdc peripherals.xdc buttons.xdc}')
patch('soc/board/route_board.tcl','source $here/audit_sd_io.tcl','source $here/audit_sd_io.tcl\nsource $here/audit_buttons.tcl')
patch('soc/board/build_board.tcl','set_false_path -from [get_ports rst_n]','''set_false_path -from [get_ports rst_n]
# Cut only asynchronous button-pad -> first synchronizer stage. Later stages
# and the complete debounce/event/interrupt paths remain timed normally.
set button_meta [get_cells -hier -regexp {.*buttons/sync_meta_reg.*}]
if {[llength $button_meta]!=5} {error "Missing five button input synchronizers"}
set_false_path -from [get_ports {buttons_n[*]}] -to [get_pins -of_objects $button_meta -filter {REF_PIN_NAME == D}]''')
patch('soc/tests/tb_axi_fabric.sv',"8:a=64'h10009000;default:a=64'h0c000000;", "8:a=64'h10009000;9:a=64'h0c000000;10:a=64'h1000a000;11:a=64'h1000b000;12:a=64'h1000c000;default:a=0;")
report={'hardware_tested':False,'baseline':'variants/l1-16k-dma3-lru-ram','changes':changes,'mmio':'0x1000c000..0x1000c027','plic_source':7,'buttons':5,'fabric_clock_hz':100000000,'debounce_cycles':2000000,'debounce_ms':20}
(out/'buttons-source-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('PREPARED_BUTTON_SOC '+str(out))
