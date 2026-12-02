"""시뮬레이션·단위 합성 결과를 확인하고 저장소에 검증 요약을 남긴다."""
import argparse,hashlib,json,re
from pathlib import Path
here=Path(__file__).resolve().parents[1];repo=here.parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--synthesis',type=Path,required=True);args=ap.parse_args()
logs=args.prepared/'reports'
button=(logs/'buttons-test.log').read_text(encoding='utf-8');cpu=(logs/'buttons-cpu-test.log').read_text(encoding='utf-8');fabric=(logs/'fabric-test.log').read_text(encoding='utf-8');lint=(logs/'soc-lint.log').read_text(encoding='utf-8')
assert 'PASS_BUTTON_SOC' in button and 'PASS_BUTTON_RV32_CPU' in cpu and fabric.count('PASS AXI_FABRIC')==3
assert not re.search(r'%(Error|Warning-(LATCH|MULTIDRIVEN|UNOPTFLAT))',lint)
for text in [button,cpu,fabric]:assert not re.search(r'%Error|%Fatal|Aborting',text)
manifest=json.loads((args.prepared/'buttons-source-manifest.json').read_text(encoding='utf-8'))
for name,entry in manifest['changes'].items():
 assert hashlib.sha256((args.prepared/name).read_bytes()).hexdigest()==entry['sha256'],name
 if entry['baseline_sha256'] is not None:assert hashlib.sha256((repo/manifest['baseline']/name).read_bytes()).hexdigest()==entry['baseline_sha256'],name
pins=(args.synthesis/'button-pins.tsv').read_text(encoding='utf-8').splitlines();assert len(pins)==6
pinout=json.loads((here/'board/pinout.json').read_text(encoding='utf-8'))
for line,entry in zip(pins[1:],pinout['buttons']):assert line.split('\t')==[entry['key'],entry['port'],entry['package_pin'],'14','LVCMOS33']
util=(args.synthesis/'utilization.rpt').read_text(encoding='utf-8')
def used(name):return int(re.search(r'\|\s*'+re.escape(name)+r'\s*\|\s*(\d+)',util)[1])
summary=dict(version='board-buttons-v1',date='2026-11-25',hardware_tested=False,board_contacted=False,physical_wiring_changed=False,baseline_modified=False,full_board_routed=False,bitstream_generated=False,sd_image_changed=False,linux_input_driver=False,wm_binding=False,button_count=5,mmio_base='0x1000c000',mmio_bytes=40,plic_source=7,fabric_hz=100000000,debounce_cycles=2000000,debounce_ms=20,checks={'button_axi_plic_simulation':'PASS','real_rv32_mmio_and_plic_program':'PASS','full_soc_lint_no_latch_multidriver_loop':'PASS','legacy_fabric_three_seeds':'PASS','vivado_2022_2_unit_synthesis_and_package_pins':'PASS'},button_test=button.splitlines()[0],cpu_test=cpu.splitlines()[0],unit_synthesis={'part':'xc7a200tfbg484-2','slice_luts':used('Slice LUTs*'),'slice_registers':used('Slice Registers'),'synchronizer_registers':15,'bank':14,'iostandard':'LVCMOS33','full_board_timing_verified':False,'notes':'Out-of-context synthesis only. Async pad paths are cut only to the first synchronizer. report_cdc skips unclocked primary input ports; structural synchronizer properties are checked separately.'},pinout_sha256=hashlib.sha256((here/'board/pinout.json').read_bytes()).hexdigest(),source_manifest=manifest)
out=here/'results';out.mkdir(exist_ok=True);(out/'validation.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print('PASS_BUTTON_REPORTS')
