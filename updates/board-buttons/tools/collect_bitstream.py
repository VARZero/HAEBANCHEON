"""전체 배선·타이밍·핀 검사와 입력 해시를 확인한 비트스트림만 배포 폴더에 모은다."""
import argparse,hashlib,json,re,shutil
from datetime import datetime,timezone
from pathlib import Path
here=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--route',type=Path,required=True);ap.add_argument('--console',type=Path,required=True);ap.add_argument('--strategy',default='fresh placement and targeted output fanout');ap.add_argument('--reference-checkpoint',type=Path);ap.add_argument('--input-checkpoint',type=Path);args=ap.parse_args()
base=args.build;route=args.route
def read(name):return (route/name).read_text(encoding='utf-8',errors='replace')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
console=args.console.read_text(encoding='utf-8',errors='replace')
for marker in ['PASS KFB_BOSIO_BOARD_ROUTE','PASS KFB_BOARD_ROUTED_AUDIT','PASS NATIVE_SD_PAD_AND_PHASE_TIMING_AUDIT','PASS_BUTTON_ROUTED_PINS_AND_SYNCHRONIZERS']:assert marker in console,marker
assert not re.search(r'^ERROR:',console,re.M),'tool reported an error'
timing=read('timing_routed.rpt');lines=timing.splitlines();header=next(i for i,line in enumerate(lines) if line.strip().startswith('WNS(ns)'));row=lines[header+2].split()
t={name:float(row[i]) for name,i in {'wns':0,'tns':1,'whs':4,'ths':5,'wpws':8,'tpws':9}.items()}
assert min(t.values())>=0 and t['tns']==t['ths']==t['tpws']==0,t
for name in ['no_clock','unconstrained_internal_endpoints','multiple_clock','loops','latch_loops']:
 match=re.search(r'checking '+name+r' \((\d+)\)',timing);assert match and int(match[1])==0,name
status=read('route_status.rpt')
def nets(label):return int(re.search(re.escape(label)+r'\.+\s*:\s*(\d+)',status)[1])
assert nets('# of routable nets')==nets('# of fully routed nets')>0 and nets('# of nets with routing errors')==0
assert 'VIOLATED' not in read('bus_skew.rpt')
assert not re.search(r'^CDC-\d+\s+(Warning|Critical)\s+[1-9]',read('cdc.rpt'),re.M)
drc=read('drc.rpt');assert not re.search(r'^\|[^\n|]+\|\s*(Error|Critical Warning)\s*\|',drc,re.M)
warnings={code:int(n) for code,n in re.findall(r'^\|\s*([A-Z0-9-]+)\s*\|\s*Warning\s*\|[^|]+\|\s*(\d+)\s*\|',drc,re.M)}
assert warnings=={'BUFC-1':4,'REQP-1709':1},warnings
clock_text=read('clocks.rpt');periods={name:float(re.search(r'^'+name+r'\s+([0-9.]+)',clock_text,re.M)[1]) for name in ['cpu_raw','clk_pll_i','pixel_raw','serial_raw','sd_native_clk']}
assert periods['cpu_raw']==20 and periods['clk_pll_i']==10 and periods['sd_native_clk']==40,periods
assert abs(periods['pixel_raw']-1000/74.25)<.001 and abs(periods['serial_raw']-1000/371.25)<.001
xdc=read('resolved_constraints.xdc');reserve={}
for line in xdc.splitlines():
 m=re.match(r'set_clock_uncertainty -setup ([0-9.]+) ',line)
 if m:
  for clock in ['cpu_raw','clk_pll_i']:
   if re.search(r'\b'+clock+r'\b',line):reserve[clock]=float(m[1])
assert reserve=={'cpu_raw':.3,'clk_pll_i':.3},reserve
pins=read('button_pins_routed.tsv').splitlines();pinout=json.loads((here/'board/pinout.json').read_text(encoding='utf-8'));assert len(pins)==6
for line,expected in zip(pins[1:],pinout['buttons']):assert line.split('\t')[:4]==[expected['key'],expected['port'],expected['package_pin'],'14']
inputs_path=base/'full-build-inputs.json';inputs=json.loads(inputs_path.read_text(encoding='utf-8'))
for name,value in inputs['source_files'].items():assert sha(base/'source'/name)==value,name
for name,value in inputs['external_files'].items():assert sha(Path(name))==value,name
util=read('utilization.rpt')
def used(name):return float(re.search(r'^\|\s*'+re.escape(name)+r'\s*\|\s*([0-9.]+)',util,re.M)[1])
resources={name:used(label) for name,label in {'lut':'Slice LUTs','ff':'Slice Registers','bram_tiles':'Block RAM Tile','dsp':'DSPs','slices':'Slice'}.items()}
bit=route/'ORYUKDO-Gen3-BOSIO-KFB.bit';assert bit.stat().st_size>1000000 and b'7a200tfbg484' in bit.read_bytes()[:1024]
release=base/'release';release.mkdir(exist_ok=True);target=release/'HAEBANCHEON-KFB-BUTTONS-v1.bit';shutil.copyfile(bit,target);assert sha(target)==sha(bit)
for source,name in [(inputs_path,'full-build-inputs.json'),(here/'board/pinout.json','pinout.json'),(here/'software/buttons_regs.h','buttons_regs.h')]:shutil.copyfile(source,release/name)
reports=release/'reports';reports.mkdir(exist_ok=True)
report_hashes={}
for name in ['timing_routed.rpt','route_status.rpt','clocks.rpt','io.rpt','bus_skew.rpt','cdc.rpt','drc.rpt','utilization.rpt','resolved_constraints.xdc','button_pins_routed.tsv','button_sync_timing.tsv']:
 shutil.copyfile(route/name,reports/name);report_hashes[name]=sha(reports/name)
for name in ['reuse_before_place.rpt','reuse_after_place.rpt']:
 if (route/name).is_file():shutil.copyfile(route/name,reports/name);report_hashes[name]=sha(reports/name)
shutil.copyfile(args.console,reports/'route-console.log');report_hashes['route-console.log']=sha(reports/'route-console.log')
result={'result':'PASS_FULL_BOARD_BITSTREAM','part':'xc7a200tfbg484-2','top':'gen3_kfb_bosio','buttons':5,'mmio_base':'0x1000c000','plic_source':7,'bitstream':str(target),'bytes':target.stat().st_size,'sha256':sha(target),'timing_ns':t,'clock_period_ns':periods,'setup_reserve_ns':reserve,'resources':resources,'fully_routed':True,'cdc_warning_critical':0,'known_mig_drc_warnings':warnings,'routed_button_pins':pins[1:],'routed_checkpoint_sha256':sha(route/'routed.dcp'),'build_inputs_sha256':sha(inputs_path),'physical_board_tested':False,'board_programmed':False,'linux_input_driver':False,'wm_binding':False,'sd_image_changed':False}
result['created_utc']=datetime.now(timezone.utc).isoformat()
result['reports_sha256']=report_hashes
result['strategy']=args.strategy
result['tool_critical_warnings']=[line for line in console.splitlines() if line.startswith('CRITICAL WARNING:')]
if args.reference_checkpoint:result['physical_reference']={'path':str(args.reference_checkpoint),'sha256':sha(args.reference_checkpoint)}
if args.input_checkpoint:result['implementation_input_checkpoint']={'path':str(args.input_checkpoint),'sha256':sha(args.input_checkpoint)}
(release/'manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');out=here/'results';out.mkdir(exist_ok=True);(out/'bitstream.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
