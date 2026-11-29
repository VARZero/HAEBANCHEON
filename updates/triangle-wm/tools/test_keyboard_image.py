"""Boot the actual delivered kernel/RV32 apps. QEMU does not emulate board SPI."""
import argparse,hashlib,importlib.util,json,shlex,struct,subprocess,tempfile
from pathlib import Path
repo=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('smoke',repo/'software/userland/tests/qemu_smoke.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
ap=argparse.ArgumentParser();ap.add_argument('--image',type=Path,default=Path('/var/tmp/triangle-keyboard-v16/release/HAEBANCHEON-keyboard-v16.img'));ap.add_argument('--output',type=Path,default=Path('/var/tmp/triangle-keyboard-v16/qemu'));ap.add_argument('--reference-app',type=Path,help='v17: compare actual RV32 UI pixels against the native app');a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
layout=s.image.inspect_image(a.image)
expected_version=json.loads((a.image.parent/'manifest.json').read_text()).get('version','fixed-wm-design-v17') if a.reference_app else None
identity=json.loads((a.image.parent/'manifest.json').read_text()) if a.reference_app else {}
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);loaders=[];references={}
 if a.reference_app:
  for kind in (['control','settings','editor'] if identity.get('library_design') else ['control','settings']):
   frame=root/(kind+'.ppm');subprocess.run([str(a.reference_app),kind,'--file','/nonexistent/v19-note.txt','--render',str(frame)],check=True)
   references[kind]=hashlib.sha256(frame.read_bytes()).hexdigest()
 with a.image.open('rb') as f:
  f.seek(s.image.HEADER+512)
  for i,seg in enumerate(layout['segments']):
   p=root/str(i);p.write_bytes(f.read(seg['sectors']*512))
   if i!=2:loaders+=['-device',f'loader,file={p},addr={seg["address"]},force-raw=on']
 dtb=root/'qemu.dtb';dts=root/'qemu.dts';dts.write_text(s.qemu_dts());subprocess.run(['dtc','-I','dts','-O','dtb','-o',str(dtb),str(dts)],check=True)
 entry=root/'entry';entry.write_bytes(struct.pack('<4I',0x00000513,0x87f005b7,0x800002b7,0x00028067))
 loaders+=['-device',f'loader,file={dtb},addr=0x87f00000,force-raw=on','-device',f'loader,file={entry},addr=0x80200000,force-raw=on,cpu-num=0']
 cmd=['qemu-system-riscv32','-machine','virt','-cpu','rv32,c=false,f=false,d=false,v=false,zfa=false,zawrs=false','-m','1G','-smp','1','-bios','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-drive',f'file={a.image},if=none,format=raw,id=sd,snapshot=on','-device','virtio-blk-device,drive=sd,bus=virtio-mmio-bus.0']+loaders
 with (a.output/'uart.log').open('wb') as log:
  c=s.Console(cmd,log)
  try:
   c.until(rb'haebancheon# ',timeout=120)
   c.run('test "$(uname -r)" = 6.12.0-haebancheon-keyboard && test -c /dev/uinput && test -d /sys/bus/platform/drivers/haebancheon-peripherals',timeout=30)
   if references:
    probe="import json; b=json.load(open('/etc/triangle-wm-build.json')); f=json.load(open('/usr/share/triangle-wm/ui-font.json')); assert b['version']=="+repr(expected_version)+"; assert b['home_refresh_seconds']==10; assert f['glyphs']==11361; assert len(json.load(open('/etc/boayo/apps.json'))['apps'])==5"
    c.run('test -s /usr/share/triangle-wm/NotoSansKR-OFL.txt && python3 -c '+shlex.quote(probe),timeout=60)
    if identity.get('editor_empty_selection_fix'):
     c.run('python3 -c '+shlex.quote("import json; b=json.load(open('/etc/triangle-wm-build.json')); assert b['revision']=="+repr(identity['revision'])+" and b['editor_empty_selection_fix']"),timeout=60)
    if identity.get('font_readability'):
     c.run('python3 -c '+shlex.quote("import json; b=json.load(open('/etc/triangle-wm-build.json')); f=json.load(open('/usr/share/triangle-wm/document-font.json')); u=json.load(open('/usr/share/triangle-wm/ui-font.json')); assert b['ui_design']=='library-readable-ko-v20' and f['glyphs']==95 and f['bitmap_bytes']==7600 and f['cell']==[12,20] and u['coverage_bits']==2 and u['large_pixel_size']==32"),timeout=60)
    elif identity.get('library_design'):
     c.run('python3 -c '+shlex.quote("import json; b=json.load(open('/etc/triangle-wm-build.json')); f=json.load(open('/usr/share/triangle-wm/document-font.json')); assert b['ui_design']=='library-ko-v19' and f['glyphs']==95 and f['bitmap_bytes']==3420"),timeout=60)
    for kind,digest in references.items():
     c.run('triangle-examples '+kind+' --file /nonexistent/v19-note.txt --render /tmp/boayo-'+kind+'.ppm',timeout=120)
     check=c.run('sha256sum /tmp/boayo-'+kind+'.ppm',timeout=30)
     assert (digest+'  /tmp/boayo-'+kind+'.ppm').encode() in check,(kind,'RV32 UI differs from native reference')
   result=c.run('KEYBOARD_GUEST=1 python3 /usr/share/triangle-wm/tests/test_keyboard_navigation.py /usr/bin/triangle-boayo-fixed /usr/bin/triangle-examples /usr/bin/boayo-input',timeout=300)
   assert b'PASS_KEYBOARD_NAVIGATION' in result
   if identity.get('gaze_focus'):
    result=c.run('KEYBOARD_GUEST=1 python3 /usr/share/triangle-wm/tests/test_gaze_focus.py /usr/bin/triangle-boayo-fixed',timeout=300)
    assert b'PASS_GAZE_FOCUS' in result
   c.run('triangle-fixed-start mock && test -x /run/triangle-wm-runtime/boayo-input && boayo-input --key Home',timeout=120)
   c.run('sleep 2; triangle-boayo-fixed --ctl \'{"op":"get_state"}\' | grep "BoAYO launcher"',timeout=120)
   c.run('triangle-fixed-start stop',timeout=30)
  finally:c.close()
report={'result':'PASS_KEYBOARD_QEMU_IMAGE','image_sha256':s.image.sha(a.image),'kernel_release':'6.12.0-haebancheon-keyboard','actual_rv32_apps':True,'tty_pty_navigation':True,'stdin_ctrl_c_restoration':True,'home_launcher':True,'staged_startup':True,'hardware_tested':False,'scope':'Actual RV32 binaries on delivered Linux kernel, TTY/PTTY and binary WM input. QEMU virt device tree only; board MMIO SPI/I2C/UART, ESP32, HDMI and physical latency are not emulated.'}
if a.reference_app:report.update(version=expected_version,ui_font_and_catalog=True,rv32_native_ui_pixel_match=references,home_singleton_and_current_pose=True)
if identity.get('editor_empty_selection_fix'):report.update(revision=identity['revision'],editor_empty_selection_fix=True)
if identity.get('gaze_focus'):report.update(gaze_focus=True)
(a.output/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
