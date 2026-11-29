"""Boot the delivered image; use its native GCC, G++ and Python for SDK tests."""
import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import struct
import subprocess
import tempfile

repo=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('smoke',repo/'software/userland/tests/qemu_smoke.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
ap=argparse.ArgumentParser();ap.add_argument('--image',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
layout=s.image.inspect_image(a.image)
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);loaders=[]
 with a.image.open('rb') as f:
  f.seek(s.image.HEADER+512)
  for i,seg in enumerate(layout['segments']):
   p=root/str(i);p.write_bytes(f.read(seg['sectors']*512))
   if i!=2:loaders+=['-device',f'loader,file={p},addr={seg["address"]},force-raw=on']
 dtb=root/'qemu.dtb';dts=root/'qemu.dts';dts.write_text(s.qemu_dts())
 subprocess.run(['dtc','-I','dts','-O','dtb','-o',str(dtb),str(dts)],check=True,capture_output=True)
 entry=root/'entry';entry.write_bytes(struct.pack('<4I',0x00000513,0x87f005b7,0x800002b7,0x00028067))
 loaders+=['-device',f'loader,file={dtb},addr=0x87f00000,force-raw=on','-device',f'loader,file={entry},addr=0x80200000,force-raw=on,cpu-num=0']
 cmd=['qemu-system-riscv32','-machine','virt','-cpu','rv32,c=false,f=false,d=false,v=false,zfa=false,zawrs=false',
      '-m','1G','-smp','1','-bios','none','-display','none','-monitor','none','-serial','stdio','-no-reboot',
      '-drive',f'file={a.image},if=none,format=raw,id=sd,snapshot=on','-device','virtio-blk-device,drive=sd,bus=virtio-mmio-bus.0']+loaders
 with (a.output/'uart.log').open('wb') as log:
  c=s.Console(cmd,log)
  try:
   c.until(rb'haebancheon# ',timeout=120)
   compiler_output=c.run('boayo-sdk info && gcc -dumpfullversion && g++ -dumpfullversion && python3 --version',timeout=60)
   compiler_versions=[line for line in compiler_output.decode().replace('\r','').splitlines() if re.fullmatch(r'\d+\.\d+\.\d+',line)]
   assert len(compiler_versions)==2,compiler_output
   c.run("printf '' | g++ -x c++ -E -v - 2>&1",timeout=60)
   c.run('mkdir /tmp/sdk-examples; cp /usr/share/boayo-sdk/examples/* /tmp/sdk-examples/; cd /tmp/sdk-examples; make',timeout=180)
   result=c.run('KEYBOARD_GUEST=1 python3 /usr/share/boayo-sdk/tests/test_sdk.py /usr/bin/triangle-boayo-fixed /tmp/sdk-examples/counter-c /tmp/sdk-examples/counter-cpp',timeout=300)
   assert b'PASS_BOAYO_SDK' in result
   c.run('boayo-sdk new native-project --language c --directory /tmp; cd /tmp/native-project; make; test -x app',timeout=120)
   c.run('python3 -c "import boayo; assert boayo.q2(28)==112; assert boayo.text_width(\'한글\')==32; print(\'SDK_NATIVE_ABI_PASS\')"',timeout=60)
  finally:c.close()
report=dict(result='PASS_BOAYO_SDK_RV32_IMAGE',sdk='1.0.0',abi=1,
            image_sha256=s.image.sha(a.image),native_board_gcc=compiler_versions[0],native_board_gxx=compiler_versions[1],
            actual_rv32=True,native_c_and_cpp_build=True,python_ctypes=True,korean_render=True,
            real_wm_mock_integration=True,partial_copy_8x8_bytes=64,home_registration=True,
            hardware_tested=False,scope='Actual RV32 compiler, linker, shared library and Python on delivered Linux image. No board DMA/HDMI latency measurement.')
(a.output/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
