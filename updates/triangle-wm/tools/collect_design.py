"""v17 PC·RV32 검사 결과와 선택한 SD 이미지 파일을 모은다. 실물 장치에는 접근하지 않는다."""
import argparse, hashlib, json, re, shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--build',type=Path,default=Path('/var/tmp/triangle-design-v17'))
p.add_argument('--output',type=Path,default=Path('/mnt/d/temp/boayo-design-v17'))
p.add_argument('--image',type=Path,help='include the packaged image after its matching QEMU boot test')
a=p.parse_args();repo=Path(__file__).resolve().parents[3];src=repo/'updates/triangle-wm'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
features=json.loads((a.build/'userland/features.json').read_text())
assert features['ui_design'] in ['large-icons-ko-v17','library-ko-v19','library-readable-ko-v20']
version='fixed-wm-readable-v20' if features.get('font_readability') else 'fixed-wm-library-v19' if features.get('library_design') else 'fixed-wm-usability-v18' if features.get('editor_usability') else 'fixed-wm-design-v17'
label='READABLE_V20' if features.get('font_readability') else 'LIBRARY_V19' if features.get('library_design') else 'USABILITY_V18' if features.get('editor_usability') else 'DESIGN_V17'
if features.get('editor_publication'):version='fixed-wm-responsive-v21';label='RESPONSIVE_V21'
if features.get('window_activation'):version='fixed-wm-view-launch-v22';label='VIEW_LAUNCH_V22'
if features.get('gaze_focus'):version='fixed-wm-gaze-focus-v23';label='GAZE_FOCUS_V23'
if features.get('gaze_raise'):version='fixed-wm-gaze-raise-v24';label='GAZE_RAISE_V24'
if features.get('ui_control_cache'):version='fixed-wm-control-cache-v25';label='CONTROL_CACHE_V25'
if features.get('window_policy'):version='fixed-wm-central-policy-v26';label='WM_POLICY_V26'
log=(a.build/'validation/native.log').read_text()
checks=['PASS_UI_DESIGN','PASS_KEY_TRANSPORT','PASS_LARGE_CONTROLS','PASS_KEYBOARD_NAVIGATION','PASS_SPI_KEYBOARD','PASS_APP_EVENTS','PASS_NATIVE_EXAMPLES','PASS_DESKTOP_APPS','KEYBOARD_NATIVE_VALIDATION_PASS']
if features.get('editor_usability'):checks+=['PASS_EDITOR_USABILITY','PASS_EXAMPLE_MODELS']
if features.get('editor_publication'):checks+=['PASS_RETAINED_EDITOR','PASS_FRAME_DAMAGE']
if features.get('window_activation'):checks+=['PASS_HOME_ACTIVATION']
if features.get('gaze_focus'):checks+=['PASS_GAZE_FOCUS']
if features.get('ui_control_cache'):checks+=['PASS_CONTROL_CACHE']
if features.get('window_policy'):checks+=['PASS_WM_LAUNCH_POLICY','PASS_FROZEN_SDK_C_CPP_PYTHON','BOAYO_SDK_VALIDATION_PASS']
for marker in checks:assert marker in log,marker
assert not re.search(r'(__.*[ds]f[23]|sin|cos|atan|sqrt|pow)',(a.build/'userland/fixed-core-symbols.txt').read_text())
font=json.loads((src/'src/ui_font_generated.json').read_text())
assert sha(src/'src/ui_font_generated.hpp')==font['generated_sha256']
dest=a.output/'bin';dest.mkdir(parents=True,exist_ok=True)
for name,digest in features['binaries'].items():
    path=a.build/'userland'/name;assert sha(path)==digest,name;shutil.copyfile(path,dest/name)
shutil.copyfile(src/'config/apps.json',a.output/'apps.json')
shutil.copyfile(src/'assets/NotoSansKR-OFL.txt',a.output/'NotoSansKR-OFL.txt')
shutil.copyfile(a.build/'validation/native.log',a.output/'native-tests.log')
paths=list((src/'src').glob('*'))+[src/'tools'/n for n in ['build_fixed.sh','validate_keyboard.sh','generate_ui_font.py','generate_readable_ui_font.py','generate_document_font.py','collect_design.py','package_fixed.py','test_keyboard_image.py']]+[src/'config/apps.json',src/'tests/test_keyboard_navigation.py',src/'tests/check_ui_design.cpp',src/'tests/check_editor_usability.cpp']
if features.get('editor_publication'):paths += [src/'tests'/n for n in ['check_retained_editor.cpp','check_frame_damage.cpp','test_frame_damage.py']]
if features.get('window_activation'):paths += [src/'tests/test_home_activation.py']
if features.get('gaze_focus'):paths += [src/'tests/test_gaze_focus.py']
if features.get('ui_control_cache'):paths += [src/'tests/check_control_cache.cpp',src/'tools/validate_control_cache.sh',src/'tools/validate_control_integration.sh']
if features.get('window_policy'):paths += [f for f in (src/'sdk').rglob('*') if f.is_file() and f.suffix in ('.cpp','.h','.hpp','.py','.sh') and '__pycache__' not in f.parts]+[src/'tools/validate_wm_policy.sh',src/'tools/freeze_policy_clients.py',src/'tests/test_wm_launch_policy.py',src/'tests/legacy_launch_fixture.py']
result=dict(result='PASS_'+label+'_NATIVE_AND_RV32_BUILD',created_kst=datetime.now(timezone(timedelta(hours=9))).isoformat(),
    version=version,checks=checks,binaries=features['binaries'],font=font,
    sources_sha256={str(f.relative_to(src)):sha(f) for f in paths if f.is_file()},
    board_contacted=False,hardware_tested=False,hardware_latency_measured=False,sd_image_created=False,rv32_guest_boot_tested=False,
    scope_ko='실제 PC WM·앱·TTY·PTY 통합 검사와 RV32 교차 빌드. 새 SD 이미지 제작·보드 배포·실보드 지연 측정·RV32 게스트 실행 검사는 수행하지 않음.')
if features.get('editor_empty_selection_fix'):result.update(revision=features['revision'],editor_empty_selection_fix=True)
if features.get('font_readability'):result.update(font_readability=features['font_readability'])
if features.get('editor_publication'):result.update(editor_publication=features['editor_publication'])
if features.get('window_activation'):result.update(window_activation=features['window_activation'])
if features.get('gaze_focus'):result.update(gaze_focus=features['gaze_focus'])
if features.get('gaze_raise'):result.update(gaze_raise=features['gaze_raise'])
if features.get('ui_control_cache'):result.update(ui_control_cache=features['ui_control_cache'])
if features.get('home_launch_origin'):result['home_launch_origin']=features['home_launch_origin']
if features.get('window_policy'):result.update(window_policy=features['window_policy'],launch_protocol=features['launch_protocol'],sdk_policy=features['sdk_policy'])
if features.get('window_policy'):
 frozen=json.loads((a.build/'frozen/frozen.json').read_text())
 result['legacy_clients']={'ref':frozen['ref'],'artifacts_sha256':frozen['artifacts_sha256'],'replaced_during_test':False}
 result['native_binaries_sha256']={n:sha(a.build/'host'/n) for n in ['triangle-boayo','triangle-examples-host','boayo-input-host']}
 result['sdk_library_sha256']=sha(a.build/'userland/sdk/lib/libboayo.so.1.0.0')
 result['native_log_sha256']=sha(a.build/'validation/native.log')
 shutil.copyfile(a.build/'userland/sdk.tar.gz',a.output/'boayo-sdk-v26.tar.gz')
 shutil.copyfile(a.build/'build.log',a.output/'build.log')
if features.get('library_design'):
 document_font=json.loads((src/'src/document_font_generated.json').read_text())
 assert sha(src/'src/document_font_generated.hpp')==document_font['generated_sha256']
 result.update(library_design=features['library_design'],document_font=document_font)
if a.image:
    manifest=json.loads((a.image.parent/'manifest.json').read_text())
    boot=json.loads((a.build/'qemu/result.json').read_text())
    digest=sha(a.image)
    assert manifest['version']==boot['version']==version
    if features.get('editor_empty_selection_fix'):assert manifest.get('revision')==boot.get('revision')==features['revision'] and boot.get('editor_empty_selection_fix')
    assert digest==manifest['sha256']==boot['image_sha256']
    assert manifest['binaries']==features['binaries']
    assert manifest['launcher_catalog_sha256']==sha(src/'config/apps.json')
    assert boot['result']=='PASS_KEYBOARD_QEMU_IMAGE' and not boot['hardware_tested']
    assert boot['home_singleton_and_current_pose'] and boot['ui_font_and_catalog']
    if features.get('gaze_focus'):assert boot.get('gaze_focus')
    assert set(boot['rv32_native_ui_pixel_match'])==({'control','settings','editor'} if features.get('library_design') else {'control','settings'})
    target=a.output/a.image.name
    assert target.resolve()!=a.image.resolve(),'output must not replace the packaged source image'
    shutil.copyfile(a.image,target);assert sha(target)==digest
    for source,name in [(a.image.parent/'manifest.json','image-manifest.json'),(a.build/'qemu/result.json','qemu-result.json'),(a.build/'qemu/uart.log','qemu-uart.log')]:shutil.copyfile(source,a.output/name)
    (a.output/'SHA256SUMS.txt').write_text(digest+'  '+a.image.name+'\n',encoding='utf-8')
    result.update(result='PASS_'+label+'_IMAGE_AND_BOOT',sd_image_created=True,rv32_guest_boot_tested=True,
        image=a.image.name,image_sha256=digest,bytes=target.stat().st_size,qemu=boot,
        kernel_release=manifest['kernel_release'],kernel_sha256=manifest['kernel_sha256'],
        scope_ko='PC 통합 검사와 최종 SD 이미지의 실제 RV32 커널·앱 부팅 검사 통과. 한글 UI 픽셀을 PC 기준과 비교하고 홈 단일 실행·현재 시선 배치를 검사함. 실물 SD 기록·보드 접속·HDMI 출력·하드웨어 지연 측정은 수행하지 않음.')
text=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
(a.output/'validation.json').write_text(text,encoding='utf-8')
report='results/readable-v20.json' if features.get('font_readability') else 'results/library-v19.json' if features.get('library_design') else 'results/usability-v18r1.json' if features.get('editor_empty_selection_fix') else 'results/usability-v18.json' if features.get('editor_usability') else 'results/design-v17.json'
if features.get('editor_publication'):report='results/responsive-v21.json'
if features.get('window_activation'):report='results/view-launch-v22.json'
if features.get('gaze_focus'):report='results/gaze-focus-v23.json'
if features.get('gaze_raise'):report='results/gaze-raise-v24.json'
if features.get('ui_control_cache'):report='results/control-cache-v25.json'
if features.get('window_policy'):report='results/wm-policy-v26.json'
(src/report).write_text(text,encoding='utf-8')
print(result['result']);print(a.output)
