"""검증 로그에서 수치를 읽어 재현 가능한 결과 파일을 만든다."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
SEEDS = (1, 7, 23)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build-root', type=Path, default=Path('/var/tmp/oryukdo-2d5i'))
    ap.add_argument('--output', type=Path, default=HERE / 'validation/results.json')
    args = ap.parse_args()
    build = args.build_root
    results = build / 'results'
    evidence = []

    def read(path):
        text = path.read_text()
        evidence.append(dict(path=str(path.relative_to(build)), sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        return text

    def cpu(path):
        text = read(path)
        hit = re.search(r'PASS CPU SD[^\n]+cycles=(\d+)', text)
        if not hit or re.search(r'%Error|FAIL|Assertion failed', text):
            raise ValueError(f'not a passing CPU log: {path}')
        return int(hit.group(1))

    perf = {}
    for label in ('candidate', 'reference'):
        rows = []
        for seed in SEEDS:
            text = read(results / f'perf-{label}-seed{seed}.log')
            rows.append(dict(seed=seed, **json.loads(text.split('PERF ', 1)[1])))
        perf[label] = dict(runs=rows, median_cycles=median(r['cycles'] for r in rows))
    fetch = []
    for seed in SEEDS:
        text = read(results / f'fetch-seed{seed}.log')
        hit = re.search(r'PASS FETCH_PAGE cases=(\d+)', text)
        if not hit:
            raise ValueError('fetch test did not pass')
        fetch.append(dict(seed=seed, cases=int(hit.group(1))))
    l1 = {}
    for name in ('l1-default', 'l1-page'):
        for seed in SEEDS:
            text = read(results / f'{name}-seed{seed}.log')
            if 'PASS L1_' not in text:
                raise ValueError('L1 test did not pass')
        l1[name] = dict(seeds=list(SEEDS), passed=True)
    integration = {}
    for backend in ('axi', 'native'):
        text = read(results / f'bosio-{backend}.log')
        runs = [int(n) for n in re.findall(r'PASS GEN3_BOSIO cycles=(\d+)', text)]
        if len(runs) != 6 or '%Error' in text:
            raise ValueError('expected six passing rendering runs per backend')
        integration[backend] = dict(cycles=runs, scenes=['uniform', 'patterned'], seeds=list(SEEDS), passed=True)
    firmware = {}
    for backend in ('axi', 'native'):
        suffix = '' if backend == 'axi' else '_native'
        firmware[f'candidate-storage-{backend}'] = [cpu(build / f'project/validation/cpu_storage{suffix}_seed{s}.log') for s in SEEDS]
        firmware[f'candidate-sv32-{backend}'] = [cpu(build / f'project/validation/cpu_sv32_{backend}_seed{s}.log') for s in SEEDS]
    firmware['reference-storage-axi'] = [cpu(build / f'reference/validation/cpu_storage_seed{s}.log') for s in SEEDS]
    firmware['reference-sv32-axi'] = [cpu(results / f'reference-cpu-sv32-seed{s}.log') for s in SEEDS]
    lint = read(results / 'soc-lint.log')
    if 'PASS lint:' not in lint:
        raise ValueError('SoC lint did not pass')
    hashes = {str(p.relative_to(HERE)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(HERE.rglob('*')) if p.is_file() and
              ('overlay' in p.relative_to(HERE).parts or 'tests' in p.relative_to(HERE).parts) and
              '__pycache__' not in p.parts}
    board_path = HERE / 'validation/board_result.json'
    board = json.loads(board_path.read_text(encoding='utf-8')) if board_path.exists() else {}
    board_matches = bool(board.get('completed') and board.get('route_passed'))
    for relative, value in hashes.items():
        relative = relative.replace('\\', '/')
        if relative.startswith('overlay/'):
            suffix = '/' + relative.removeprefix('overlay/')
            board_matches &= any(path.replace('\\', '/').endswith(suffix) and value == expected
                                 for path, expected in board.get('input_sha256', {}).items())
    obj = dict(date='2026-11-30', base_ref='4727d52831c2e7a0fb19d73bba0e8952002bc55d',
               configuration='2d5i-page-fetch', board_tested=bool(board_matches and board.get('board_tested')),
               hdmi_tested=bool(board_matches and board.get('hdmi_tested')),
               board_place_and_route_tested=bool(board_matches), bitstream_generated=bool(board_matches and board.get('bitstream_generated')),
               tools={'verilator': '5.020', 'firmware_gcc': '13.2.0', 'vivado': '2022.2'},
               fetch_model=dict(instructions=96, description='One virtual page; fixed per-word latency plus seeded stalls. Not CPU throughput.',
                                measurements=perf),
               fetch_correctness=fetch, l1=l1, bosio=integration, cpu_firmware_cycles=firmware,
               source_sha256=hashes, log_evidence=evidence)
    if board_matches:
        obj['board_implementation_report'] = dict(file='board_result.json', sha256=hashlib.sha256(board_path.read_bytes()).hexdigest(),
                                                completed_utc=board.get('updated_utc'))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # Keep compact PASS/counter excerpts rather than megabytes of build output.
    excerpt = []
    for item in evidence:
        path = build / item['path']
        excerpt += [f"[{item['path']}]"]
        excerpt += [line for line in path.read_text().splitlines() if line.startswith(('PASS ', 'PERF '))]
    args.output.with_name('실행_기록.txt').write_text('\n'.join(excerpt) + '\n', encoding='utf-8')
    print('WROTE', args.output)


if __name__ == '__main__':
    main()
