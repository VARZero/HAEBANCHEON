"""Correct GCC 13's relative C++ search paths with a small driver wrapper.

The original target-prefixed driver is preserved. No compiler binary is patched.
"""
from pathlib import Path
import re

TRIPLE = 'riscv32-buildroot-linux-musl'

def install_wrappers(root, version, triple=TRIPLE):
    if not re.fullmatch(r'\d+\.\d+\.\d+', version) or not re.fullmatch(r'[A-Za-z0-9_-]+', triple):
        raise ValueError('invalid compiler version or target')
    header = '/usr/include/c++/' + version
    content = ('#!/bin/sh\n# Native GCC has relative built-in C++ header paths.\n'
               'exec /usr/bin/' + triple + '-g++ -isystem ' + header +
               ' -isystem ' + header + '/' + triple + ' -isystem ' + header + '/backward "$@"\n')
    directory = Path(root)/'usr/bin';directory.mkdir(parents=True, exist_ok=True)
    for name in ['g++', 'c++']:
        dest=directory/name;temp=directory/(name+'.include-fix')
        if temp.is_symlink():temp.unlink()
        temp.write_text(content,encoding='utf-8');temp.chmod(0o755);temp.replace(dest)

def repair(root):
    root=Path(root)
    if not (root/'usr/bin'/ (TRIPLE+'-g++')).is_file():return False
    headers=root/'usr/include/c++'
    versions=[p.name for p in headers.iterdir() if p.is_dir() and re.fullmatch(r'\d+\.\d+\.\d+',p.name)] if headers.exists() else []
    if len(versions)!=1:raise ValueError('cannot select native C++ headers')
    install_wrappers(root, versions[0]);return True

if __name__=='__main__':
    import sys
    if not repair(sys.argv[1]):raise SystemExit('native C++ driver is missing')
