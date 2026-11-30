"""Stage the pinned verified design plus this CPU candidate; no baseline edits."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

BASE_REF = '4727d52831c2e7a0fb19d73bba0e8952002bc55d'
BASE_DIR = 'variants/l1-16k-dma3-lru-ram'
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]

def stage(output, baseline=False):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    marker = output / 'cpu-candidate-stage.json'
    if any(output.iterdir()) and not marker.exists():
        raise ValueError('output must be empty or an existing candidate stage')
    git = ['git']
    # A Windows worktree's .git pointer is not understood by WSL Git.
    pointer = REPO / '.git'
    if os.name != 'nt' and pointer.is_file():
        directory = pointer.read_text().strip().removeprefix('gitdir: ').replace('\\', '/')
        if len(directory) > 2 and directory[1] == ':':
            directory = '/mnt/' + directory[0].lower() + directory[2:]
            git += ['--git-dir=' + directory]
    archive = subprocess.check_output(git + ['archive', BASE_REF, BASE_DIR], cwd=REPO)
    hashes = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for entry in tar:
            if not entry.isfile():
                continue
            relative = Path(entry.name).relative_to(BASE_DIR)
            if not relative.parts or relative.parts[0] not in ('soc', 'rtl', 'gen2', 'software'):
                continue
            if any(part in ('reports', 'validation', 'provenance', '__pycache__') for part in relative.parts):
                continue
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('invalid archive path')
            data = tar.extractfile(entry).read()
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data); target.chmod(entry.mode)
            hashes[str(relative)] = hashlib.sha256(data).hexdigest()
    overrides = {}
    if not baseline:
        for source in sorted((HERE / 'overlay').rglob('*')):
            if not source.is_file():
                continue
            relative = source.relative_to(HERE / 'overlay')
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            overrides[str(relative)] = hashlib.sha256(source.read_bytes()).hexdigest()
    # The standalone integration regression uses the installed official XPMs.
    # Board synthesis also needs the separately downloaded HDMI IP payload.
    hdmi = REPO / BASE_DIR / 'soc/board/vendor/digilent_rgb2dvi/src'
    if hdmi.exists():
        shutil.copytree(hdmi, output / 'soc/board/vendor/digilent_rgb2dvi/src', dirs_exist_ok=True)
    info = dict(base_ref=BASE_REF, base=BASE_DIR, configuration='3d5i-reference' if baseline else '2d5i-page-fetch',
                base_files=hashes, overrides=overrides, hardware_tested=False)
    marker.write_text(json.dumps(info, indent=2) + '\n')
    print('STAGED', info['configuration'], output)
    return output

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path); ap.add_argument('--baseline', action='store_true')
    a = ap.parse_args(); stage(a.output, a.baseline)
