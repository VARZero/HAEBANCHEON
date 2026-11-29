#!/usr/bin/env python3
"""Install an extracted SDK; --root stages an image tree, never probes host Python."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sysconfig
import importlib.util

def install(package, root=Path('/'), python_dir=None, verify=True):
    package, root = Path(package), Path(root)
    manifest = json.loads((package/'manifest.json').read_text())
    for name, digest in manifest['files'].items():
        path = Path(name)
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('invalid SDK manifest path')
        if verify and hashlib.sha256((package/path).read_bytes()).hexdigest() != digest:
            raise ValueError('SDK file checksum mismatch: '+name)
    if python_dir is None:
        if root.resolve() != Path('/'):
            raise ValueError('--root requires --python-dir /usr/lib/pythonX.Y/site-packages')
        python_dir = sysconfig.get_path('purelib')
    python_dir = Path(python_dir)
    if not python_dir.is_absolute() or '..' in python_dir.parts:
        raise ValueError('Python installation path must be absolute')
    def copy(source, target, mode=0o644):
        dest=root/str(target).lstrip('/')
        dest.parent.mkdir(parents=True,exist_ok=True)
        # Avoid following a library symlink left by an older installation.
        temp=dest.with_name(dest.name+'.sdk-new')
        if temp.is_symlink():temp.unlink()
        shutil.copyfile(source,temp);temp.chmod(mode);temp.replace(dest)
    for f in (package/'include').iterdir():copy(f,'/usr/include/'+f.name)
    copy(package/'lib/libboayo.so.1.0.0','/usr/lib/libboayo.so.1.0.0',0o755)
    for name,target in [('libboayo.so.1','libboayo.so.1.0.0'),('libboayo.so','libboayo.so.1')]:
        dest=root/'usr/lib'/name
        temp=dest.with_name(name+'.sdk-link')
        if temp.exists() or temp.is_symlink():temp.unlink()
        temp.symlink_to(target);temp.replace(dest)
    for f in (package/'python/boayo').glob('*.py'):copy(f,python_dir/'boayo'/f.name)
    for name in ['README.md','NotoSansKR-OFL.txt','manifest.json']:
        copy(package/name,'/usr/share/boayo-sdk/'+name)
    for folder in ['examples','source','tests']:
        for f in (package/folder).rglob('*'):
            if f.is_file():copy(f,Path('/usr/share/boayo-sdk')/folder/f.relative_to(package/folder))
    copy(package/'boayo-sdk','/usr/bin/boayo-sdk',0o755)
    spec=importlib.util.spec_from_file_location('fix_native_cxx',package/'fix_native_cxx.py')
    fix=importlib.util.module_from_spec(spec);spec.loader.exec_module(fix)
    fix.repair(root)
    return str(python_dir)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='보아요 SDK 설치')
    ap.add_argument('--root',type=Path,default=Path('/'));ap.add_argument('--python-dir')
    ap.add_argument('--verified-transfer',action='store_true',help='전송 파일의 SHA-256을 이미 확인한 경우에만 개별 파일 중복 검사를 생략')
    a=ap.parse_args()
    print('BOAYO_SDK_INSTALLED',install(Path(__file__).resolve().parent,a.root,a.python_dir,not a.verified_transfer))
