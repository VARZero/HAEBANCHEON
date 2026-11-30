"""고정된 기준본과 2d5i 후보의 시뮬레이션을 재현한다. 보드에는 접근하지 않는다."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(command, cwd, log, extra=None):
    env = dict(os.environ, **(extra or {}))
    print('RUN', log.name, flush=True)
    with log.open('w') as output:
        subprocess.run(command, cwd=cwd, env=env, stdout=output,
                       stderr=subprocess.STDOUT, check=True)
    print('PASS', log.name, flush=True)


def isolated_builds(project, build, label):
    # Only generated staging copies are edited. Separate CPU build directories
    # prevent stale Verilator models or reference/candidate collisions.
    for relative in ('software/storage/test_cpu.sh', 'software/storage/test_sv32_cache.sh'):
        target = project / relative
        text = target.read_text().replace('/var/tmp/haebancheon-l1-16k-lru-cpu-native-test', str(build / f'{label}-cpu-native'))
        text = text.replace('/var/tmp/haebancheon-l1-16k-lru-cpu-test', str(build / f'{label}-cpu-axi'))
        target.write_text(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build-root', type=Path, default=Path('/var/tmp/oryukdo-2d5i'))
    ap.add_argument('--reference-cpu', action='store_true', help='기준 CPU로도 동일 펌웨어를 실행')
    args = ap.parse_args()
    build = args.build_root.resolve()
    results = build / 'results'
    results.mkdir(parents=True, exist_ok=True)
    os.environ['BUILD_ROOT'] = str(build)
    run(['bash', str(HERE / 'test_fetch.sh')], HERE, results / 'fetch.log')
    run([sys.executable, str(HERE / 'test_l1.py')], HERE, results / 'l1.log')
    project = build / 'project'
    isolated_builds(project, build, 'candidate')
    run(['bash', 'soc/tools/lint.sh'], project, results / 'soc-lint.log')
    shutil.copyfile(project / 'soc/reports/lint.log', results / 'soc-lint-details.log')
    for native in (False, True):
        backend = 'native' if native else 'axi'
        run(['bash', 'software/storage/test_cpu.sh'], project,
            results / f'cpu-{backend}.log', {'KFB_NATIVE_BACKEND': str(int(native))})
    run(['bash', 'software/storage/test_sv32_cache.sh'], project, results / 'cpu-sv32.log')
    for native in (False, True):
        backend = 'native' if native else 'axi'
        run(['bash', 'soc/tools/test.sh'], project, results / f'bosio-{backend}.log',
            {'KFB_NATIVE_BACKEND': str(int(native)), 'KFB_BUILD_DIR': str(build / f'bosio-{backend}')})
    if args.reference_cpu:
        reference = build / 'reference'
        isolated_builds(reference, build, 'reference')
        run(['bash', 'software/storage/test_cpu.sh'], reference, results / 'reference-cpu-axi.log',
            {'KFB_NATIVE_BACKEND': '0'})
        for seed in (1, 7, 23):
            run([str(build / 'reference-cpu-axi/Vtb_cpu_storage'),
                 f'+image={project}/validation/cpu_sv32_axi.hex', f'+seed={seed}'],
                reference, results / f'reference-cpu-sv32-seed{seed}.log')
        run([sys.executable, str(HERE / 'summarize.py'), '--build-root', str(build),
             '--output', str(results / 'summary.json')], HERE, results / 'summarize.log')
    print('PASS ALL', results)


if __name__ == '__main__':
    main()
