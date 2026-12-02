"""수정 전 커밋에서 기본 앱·SDK를 빌드해 새 WM과의 호환 검사를 준비한다."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

REF = '139c7d2bbf54a1f3cf7fdbc096f304dc44920088'
repo = Path(__file__).resolve().parents[3]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
source = out/'source'
source.mkdir(exist_ok=True)
git = ['git']
pointer = repo/'.git'
if os.name != 'nt' and pointer.is_file():
    directory = pointer.read_text().strip().removeprefix('gitdir: ').replace('\\', '/')
    if len(directory) > 2 and directory[1] == ':':
        directory = '/mnt/'+directory[0].lower()+directory[2:]
        git += ['--git-dir='+directory]
paths = ['updates/triangle-wm', 'updates/boayo-tilebatch-v14/software/boayo/native',
         'software/userland/fix_native_cxx.py']
archive = subprocess.check_output(git+['archive', REF, *paths], cwd=repo)
hashes = {}
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
    for entry in tar:
        if not entry.isfile():
            continue
        relative = Path(entry.name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('invalid archive path')
        data = tar.extractfile(entry).read()
        target = source/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        hashes[str(relative)] = hashlib.sha256(data).hexdigest()
subprocess.run(['g++', '-std=c++17', '-O1', '-pthread',
                '-I'+str(source/paths[1]/'src'),
                str(source/'updates/triangle-wm/src/example_apps.cpp'),
                '-o', str(out/'triangle-examples-host')], check=True)
subprocess.run(['bash', str(source/'updates/triangle-wm/sdk/build.sh'), str(out/'sdk')], check=True)
subprocess.run(['make', '-C', str(out/'sdk/examples'),
                'CPPFLAGS=-I'+str(out/'sdk/include'), 'LDFLAGS=-L'+str(out/'sdk/lib')], check=True)
artifacts = [out/'triangle-examples-host', out/'sdk/lib/libboayo.so.1.0.0',
             out/'sdk/examples/counter-c', out/'sdk/examples/counter-cpp',
             out/'sdk/python/boayo/__init__.py']
(out/'frozen.json').write_text(json.dumps(dict(ref=REF, sources_sha256=hashes,
    artifacts_sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in artifacts}), indent=2)+'\n')
print('PASS_FROZEN_CLIENT_BUILD', REF)
