"""전체 비트스트림 빌드에 사용한 RTL·제약·외부 IP 해시를 기록한다."""
import argparse,hashlib,json
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--mig',type=Path,required=True);ap.add_argument('--mig-checkpoint',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
source=args.source.resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(args.mig)=='fdc0bda17a8ee1b7f41fbb0121ed2e61751203a731781bfb394f78813bae95c8','MIG configuration differs from the reviewed baseline'
paths=[source/p.strip() for p in (source/'soc/bosio_sources.f').read_text(encoding='utf-8').splitlines() if p.strip()]
for pattern in ['*.sv','*.tcl','*.xdc','mig_a.prj']:paths.extend((source/'soc/board').glob(pattern))
paths.extend((source/'soc/board/vendor/digilent_rgb2dvi/src').glob('*'))
record={'part':'xc7a200tfbg484-2','top':'gen3_kfb_bosio','hardware_contacted':False,'source_files':{p.relative_to(source).as_posix():sha(p) for p in paths if p.is_file()},'external_files':{p.resolve().as_posix():sha(p) for p in [args.mig,args.mig_checkpoint]},'source_manifest':json.loads((source/'buttons-source-manifest.json').read_text(encoding='utf-8'))}
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print('RECORDED_BOARD_BUTTON_INPUTS',len(record['source_files']))
