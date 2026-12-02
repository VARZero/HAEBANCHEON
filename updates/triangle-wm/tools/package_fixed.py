"""Package a regular SD image. Does not touch a physical board/disk."""
import argparse,hashlib,importlib.util,json,subprocess,tempfile
from pathlib import Path
repo=Path(__file__).resolve().parents[3]
ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--output',type=Path,default=Path('/var/tmp/triangle-rim-image'));ap.add_argument('--name',default='HAEBANCHEON-tile-rim-preview.img');ap.add_argument('--sdk',type=Path,help='SDK package directory; defaults to BUILD/sdk when present');args=ap.parse_args()
base=Path(__import__('os').environ.get('TRIANGLE_IMAGE_PLATFORM','/var/tmp/triangle-publish-copy'));build=args.build;out=args.output;out.mkdir(parents=True,exist_ok=True)
features=json.loads((build/'features.json').read_text());assert features['preview'] in ['single-tile','central-move-tile-rim-resize','full-move-tile-rim-resize','full-move-solid-resize']
if features.get('keyboard_navigation'):assert (base/'kernel/include/config/kernel.release').read_text().strip()=='6.12.0-haebancheon-keyboard','keyboard build requires the new keyboard kernel platform'
def run(*args):subprocess.run(list(map(str,args)),check=True,stdout=subprocess.DEVNULL)
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
spec=importlib.util.spec_from_file_location('image',repo/'software/userland/make_image.py');image=importlib.util.module_from_spec(spec);spec.loader.exec_module(image)
rootfs=out/'rootfs.ext4'
# Always start from the checked base; repeated debugfs directory creation can
# leave orphaned inodes even when it reports that a directory already exists.
run('cp','--reflink=auto','--sparse=always',base/'rootfs.ext4',rootfs)
def install(source,target,mode='0100755'):
 run('debugfs','-w','-R',f'rm {target}',rootfs)
 run('debugfs','-w','-R',f'write {source} {target}',rootfs)
 run('debugfs','-w','-R',f'set_inode_field {target} mode {mode}',rootfs)
 with tempfile.TemporaryDirectory() as folder:
  check=Path(folder)/'check';run('debugfs','-R',f'dump {target} {check}',rootfs)
  assert check.read_bytes()==Path(source).read_bytes(),target
files={}
for name in ['triangle-boayo-fixed','triangle-app','triangle-input']+(['triangle-examples'] if 'triangle-examples' in features['binaries'] else [])+(['boayo-input'] if 'boayo-input' in features['binaries'] else []):
 install(build/name,'/usr/bin/'+name);files[name]=sha(build/name)
assert files==features['binaries'],'build binaries differ from audited features manifest'
script=repo/'updates/triangle-wm/tools/triangle-fixed-start'
install(script,'/usr/bin/triangle-fixed-start');install(script,'/etc/init.d/S99triangle-fixed')
native=repo/'updates/boayo-tilebatch-v14/software/boayo/native'
for directory in ['/usr/share/triangle-wm','/usr/share/triangle-wm/sdk','/usr/share/triangle-wm/sdk/src','/usr/share/triangle-wm/sdk/vendor']+(['/etc/boayo'] if features.get('desktop_apps') else []):
 stat=subprocess.run(['debugfs','-R',f'stat {directory}',str(rootfs)],capture_output=True,text=True,check=True)
 if 'Inode:' not in stat.stdout:run('debugfs','-w','-R',f'mkdir {directory}',rootfs)
for name in ['common.hpp','ipc.hpp','binary_wire.hpp']:
 install(native/'src'/name,'/usr/share/triangle-wm/sdk/src/'+name,'0100644')
install(native/'vendor/json.hpp','/usr/share/triangle-wm/sdk/vendor/json.hpp','0100644')
if features.get('desktop_apps'):install(repo/'updates/triangle-wm/config/apps.json','/etc/boayo/apps.json','0100644')
if features.get('keyboard_navigation'):
 run('debugfs','-w','-R','mkdir /usr/share/triangle-wm/tests',rootfs)
 for name in ['test_keyboard_navigation.py','example_test_support.py','binary_test_wire.py']+(['test_gaze_focus.py'] if features.get('gaze_focus') else []):
  install(repo/'updates/triangle-wm/tests'/name,'/usr/share/triangle-wm/tests/'+name,'0100644')
identity=dict(version='fixed-wm-single-tile-v3',geometry='integer Q24',angles='signed quarter degrees in 16-bit range; normalized yaw [-180,180)',wire='BWM1 little-endian length + CBOR integer payload; angle Q2, other fractions Q24',publication='BO_PUBLISH_COPY default; TRIANGLE_PUBLISH_COPY=0 selects checked baseline',preview='Frozen window, one central S-colored triangle patch during move; corner marker during resize. One final transform publication. TRIANGLE_PREVIEW=outline selects reference path.',execution='Startup stages executables in /run/triangle-wm-runtime before launch',feedback_target_ms=300,feedback_target_hardware_verified=False,hardware_tested=False,binaries=files)
if features['preview']=='central-move-tile-rim-resize':identity.update(version='fixed-wm-tile-rim-v4',preview='Move: 64 central cells of one tile. Resize: whole boundary triangles share immutable S-color payload; bank-local metadata differences only. Real scene and content remain frozen until one final transform publication.')
if features.get('move_marker_cells')==1024:identity.update(version='fixed-wm-full-tile-v5',move_marker_cells=1024,preview='Move: one complete 1024-cell S-colored triangle, sharing an immutable solid payload. Resize: unchanged whole boundary triangles sharing S-color payload. Frozen content, latest input and one final transform publication retained.')
if features.get('fast_motion'):identity.update(version='fixed-wm-fast-motion-v6',fast_motion=features['fast_motion'])
if features.get('fast_motion')=='PTR1-one-way-drain':identity['version']='fixed-wm-fast-motion-v7'
if features.get('fast_motion')=='PTR1-one-way-drain-bounded':identity['version']='fixed-wm-fast-motion-v8'
if features.get('demo_diagnostics')=='startup-only':identity.update(version='fixed-wm-fast-motion-v9',demo_diagnostics=features['demo_diagnostics'],runtime_priority=features['runtime_priority'])
if features.get('resize_preview')=='direct-cached':identity.update(version='fixed-wm-fast-resize-v10',resize_preview=features['resize_preview'])
if features.get('resize_preview','').startswith('direct-cached-q13'):identity.update(version='fixed-wm-fast-resize-v11',resize_preview=features['resize_preview'])
if features.get('resize_preview','').startswith('direct-cached-trig'):identity.update(version='fixed-wm-fast-resize-v12',resize_preview=features['resize_preview'])
if features.get('preview')=='full-move-solid-resize':identity.update(version='fixed-wm-solid-resize-v13',resize_preview=features['resize_preview'],window_colors=features['window_colors'],preview='Move: frozen real window and one complete shared S tile. Resize: hide captured window once, fill complete target footprint with shared S payload. Shrinking restores underlying scene, higher windows occlude. Release publishes B and latest content once.')
if features.get('example_apps'):identity.update(version='fixed-wm-ui-examples-v14',ui_controls=features['ui_controls'],application_events=features['application_events'],example_apps=features['example_apps'],example_font='resident ASCII; Korean glyphs/IME deferred',hardware_tested=False)
if features.get('desktop_apps'):identity.update(version='fixed-wm-desktop-apps-v15',desktop_apps=features['desktop_apps'],startup_app='launcher',launcher_catalog='/etc/boayo/apps.json',launcher_catalog_sha256=sha(repo/'updates/triangle-wm/config/apps.json'),terminal='PTY /bin/sh -i; 54x18 ASCII; bounded VT subset; 200 history lines',system_actions='view_set 0/0; confirmed /sbin/poweroff blocked against mock WM')
if features.get('keyboard_navigation'):identity.update(version='fixed-wm-keyboard-v16',keyboard_navigation=features['keyboard_navigation'],keyboard_transports=features['keyboard_transports'],input_app='/usr/bin/boayo-input',input_start='manual; stdin TTY by default; --tty, --event, --auto, --spi optional',linux_peripherals=['ttyS0 polling 8N1','spidev0.0 SPI master','i2c-0 master'],navigation_retry=features['navigation_retry'])
if features.get('keyboard_close_focus'):identity.update(version='fixed-wm-keyboard-v16a',keyboard_close_focus=features['keyboard_close_focus'])
if features.get('keyboard_navigation')=='Home-launcher-spatial-focus-Enter-click':identity.update(version='fixed-wm-keyboard-v16b')
if features.get('home_controls'):identity.update(version='fixed-wm-keyboard-v16c',home_controls=features['home_controls'])
if features.get('ui_design'):
 identity.update(version='fixed-wm-design-v17',ui_design=features['ui_design'],example_font=features['ui_font'],home_policy=features['home_policy'],home_refresh_seconds=10)
 install(repo/'updates/triangle-wm/assets/NotoSansKR-OFL.txt','/usr/share/triangle-wm/NotoSansKR-OFL.txt','0100644')
 install(repo/'updates/triangle-wm/src/ui_font_generated.json','/usr/share/triangle-wm/ui-font.json','0100644')
if features.get('editor_usability'):identity.update(version='fixed-wm-usability-v18',editor_usability=features['editor_usability'],output_palette=features['output_palette'])
if features.get('editor_empty_selection_fix'):identity.update(revision=features['revision'],editor_empty_selection_fix=True)
if features.get('library_design'):
 identity.update(version='fixed-wm-library-v19',library_design=features['library_design'],document_font=features['document_font'])
 install(repo/'updates/triangle-wm/src/document_font_generated.json','/usr/share/triangle-wm/document-font.json','0100644')
if features.get('font_readability'):identity.update(version='fixed-wm-readable-v20',font_readability=features['font_readability'])
if features.get('editor_publication'):identity.update(version='fixed-wm-responsive-v21',editor_publication=features['editor_publication'])
if features.get('window_activation'):identity.update(version='fixed-wm-view-launch-v22',window_activation=features['window_activation'])
if features.get('gaze_focus'):identity.update(version='fixed-wm-gaze-focus-v23',gaze_focus=features['gaze_focus'])
if features.get('gaze_raise'):identity.update(version='fixed-wm-gaze-raise-v24',gaze_raise=features['gaze_raise'])
if features.get('ui_control_cache'):identity.update(version='fixed-wm-control-cache-v25',ui_control_cache=features['ui_control_cache'])
if features.get('window_shapes'):identity.update(window_shapes=features['window_shapes'],window_shape_default=features['window_shape_default'],rectangular_ready_window=features['rectangular_ready_window'])
if features.get('home_launch_origin'):identity['home_launch_origin']=features['home_launch_origin']
if features.get('window_policy'):identity.update(version='fixed-wm-central-policy-v26',window_policy=features['window_policy'],launch_protocol=features['launch_protocol'],sdk_policy=features['sdk_policy'])
sdk=args.sdk or (build/'sdk' if (build/'sdk/manifest.json').exists() else None)
if sdk:
 import re
 listing=subprocess.run(['debugfs','-R','ls /usr/lib',str(rootfs)],capture_output=True,text=True,check=True).stdout
 versions=set(re.findall(r'python(\d+\.\d+)',listing));assert len(versions)==1,versions
 python_dir='/usr/lib/python'+versions.pop()+'/site-packages'
 installer=importlib.util.spec_from_file_location('boayo_sdk_install',sdk/'install.py');sdk_install=importlib.util.module_from_spec(installer);installer.loader.exec_module(sdk_install)
 with tempfile.TemporaryDirectory() as staged:
  stage=Path(staged);sdk_install.install(sdk,stage,python_dir)
  # The base image predates the native GCC relative-header correction.
  probe=subprocess.run(['debugfs','-R','stat /usr/bin/riscv32-buildroot-linux-musl-g++',str(rootfs)],capture_output=True,text=True,check=True)
  if 'Inode:' in probe.stdout:
   header_listing=subprocess.run(['debugfs','-R','ls /usr/include/c++',str(rootfs)],capture_output=True,text=True,check=True).stdout
   header_versions=set(re.findall(r'\b\d+\.\d+\.\d+\b',header_listing));assert len(header_versions)==1,header_versions
   fixspec=importlib.util.spec_from_file_location('fix_native_cxx',sdk/'fix_native_cxx.py');fix=importlib.util.module_from_spec(fixspec);fixspec.loader.exec_module(fix)
   fix.install_wrappers(stage,header_versions.pop())
  for item in sorted(stage.rglob('*'),key=lambda p:(len(p.parts),str(p))):
   target='/'+str(item.relative_to(stage))
   if item.is_symlink():
    run('debugfs','-w','-R',f'rm {target}',rootfs)
    run('debugfs','-w','-R',f'symlink {target} {item.readlink()}',rootfs)
   elif item.is_dir():
    stat=subprocess.run(['debugfs','-R',f'stat {target}',str(rootfs)],capture_output=True,text=True,check=True)
    if 'Inode:' not in stat.stdout:run('debugfs','-w','-R',f'mkdir {target}',rootfs)
   else:install(item,target,'0100755' if item.stat().st_mode&0o111 else '0100644')
 identity.update(application_sdk='1.0.0',sdk_abi=1,sdk_languages=['C','C++','Python3'],sdk_manual='/usr/share/boayo-sdk/README.md',sdk_python=python_dir,sdk_manifest_sha256=sha(sdk/'manifest.json'))
(out/'wm-build.json').write_text(json.dumps(identity,indent=2)+'\n');install(out/'wm-build.json','/etc/triangle-wm-build.json','0100644')
run('e2fsck','-fn',rootfs)
target=out/args.name
manifest=image.assemble(base/'images/boot/ORYUKDO-Gen3-BOSIO-KFB-1GiB-BusyBox.img',rootfs,target)
assert image.inspect_image(target)['segments']==manifest['segments']
startup='Home launcher' if features.get('desktop_apps') else 'demo'
manifest.update(identity,image=target.name,bytes=target.stat().st_size,sha256=sha(target),kernel_sha256=sha(base/'firmware/Image'),kernel_release='6.12.0-haebancheon-keyboard' if features.get('keyboard_navigation') else '6.12.0-haebancheon-publishcopy',rootfs_sha256=sha(rootfs),notes=f'BO_PUBLISH_COPY retained. Automatically stages executables in RAM and starts {startup} when /dev/bosio0 exists. Prepared offline; no physical board was contacted. Native/QEMU checks do not measure hardware latency.')
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
