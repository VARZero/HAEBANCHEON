"""2d5i 전체 보드 합성·배치·배선. 기존 타이밍·DRC·CDC 검사를 유지한다."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project', required=True, type=Path)
    ap.add_argument('--mig', required=True, type=Path)
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--vivado', default='D:/Xilinx2202/Vivado/2022.2/bin/vivado.bat')
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    project, output, mig = args.project.resolve(), args.output.resolve(), args.mig.resolve()
    here = project / 'soc/board'
    config = json.loads((project / 'cpu-candidate-stage.json').read_text())
    if config['configuration'] != '2d5i-page-fetch':
        raise ValueError('not a staged 2d5i candidate')
    expected = dict(config['base_files'], **config['overrides'])
    sources = [project / p.strip() for p in (project / 'soc/bosio_sources.f').read_text().splitlines() if p.strip()]
    sources += list(here.glob('*.sv')) + list(here.glob('*.xdc')) + list(here.glob('*.tcl'))
    sources += [here / 'mig_a.prj', here / 'vendor/digilent_rgb2dvi/upstream_sources.json']
    for source in sources:
        relative = str(source.relative_to(project))
        if relative in expected and digest(source) != expected[relative]:
            raise ValueError('staged source changed: ' + relative)
    vendor = here / 'vendor/digilent_rgb2dvi'
    upstream = json.loads((vendor / 'upstream_sources.json').read_text())
    for item in upstream['files']:
        source = vendor / item['file']
        if digest(source) != item['sha256']:
            raise ValueError('HDMI upstream mismatch')
        sources.append(source)
    sources.append(mig)
    ip_checkpoints = list(mig.parents[4].rglob('mig_7series_0.dcp'))
    if not ip_checkpoints:
        raise ValueError('MIG synthesis checkpoint missing')
    sources += ip_checkpoints
    before = {str(p): digest(p) for p in sorted(set(sources))}
    output.mkdir(parents=True, exist_ok=True)
    status_path = output / 'implementation.json'
    if args.resume:
        status = json.loads(status_path.read_text())
        if status['input_sha256'] != before:
            raise ValueError('resume inputs differ from original run')
    else:
        if any(output.iterdir()):
            raise ValueError('use an empty output directory or --resume')
        status = dict(configuration='2d5i-page-fetch', part='xc7a200tfbg484-2',
                      input_sha256=before, stages={}, board_tested=False, completed=False)

    def save():
        status['updated_utc'] = datetime.now(timezone.utc).isoformat()
        temp = status_path.with_suffix('.tmp')
        temp.write_text(json.dumps(status, indent=2) + '\n', encoding='utf-8')
        temp.replace(status_path)

    route_folder = 'route'
    status['route_directory'] = route_folder
    route_script = 'route_from_placed.tcl'
    route_args = [output / 'fanout/fanout_optimized.dcp', output / route_folder]
    stages = [
        ('synth', 'build_area_medium_synth.tcl', [output / 'synth', mig],
         'PASS KFB_BOSIO_BOARD_SYNTHESIS', ['synth/optimized.dcp']),
        ('place', 'place_only.tcl', [output / 'synth/optimized.dcp', output / 'place'],
         'PASS PLACEMENT_ONLY_NOT_ROUTED', ['place/placed_optimized.dcp']),
        ('fanout', Path(__file__).resolve().with_name('prepare_board_fanout.tcl'),
         [output / 'place/placed_optimized.dcp', output / 'fanout', here],
         'TARGETED_PROJECTOR_ENABLE_PREPARED_NOT_ROUTED', ['fanout/fanout_optimized.dcp']),
        ('route', route_script, route_args,
         'PASS KFB_BOSIO_BOARD_ROUTE', [f'{route_folder}/routed.dcp', f'{route_folder}/ORYUKDO-Gen3-BOSIO-KFB.bit']),
    ]
    save()
    for name, script, arguments, marker, products in stages:
        previous = status['stages'].get(name, {})
        if previous.get('passed'):
            if previous.get('script_sha256') and previous['script_sha256'] != digest(here / script):
                raise ValueError('completed stage script changed')
            if any(digest(output / p) != previous['output_sha256'][p] for p in products):
                raise ValueError('completed checkpoint changed')
            print('REUSE', name, flush=True)
            continue
        command = [args.vivado, '-mode', 'batch', '-nojournal', '-source', str(here / script),
                   '-log', str(output / (name + '.log')), '-tclargs', *map(str, arguments)]
        if os.name == 'nt':
            command = ['cmd.exe', '/d', '/c'] + command
        if previous and not previous.get('passed'):
            status.setdefault('previous_attempts', []).append(dict(stage=name, **previous))
        status['stages'][name] = dict(passed=False, running=True, command=command,
                                     script_sha256=digest(here / script))
        save()
        print('START', name, flush=True)
        console = output / (name + '-console.log')
        with console.open('w', encoding='utf-8') as log:
            result = subprocess.run(command, cwd=project, stdout=log, stderr=subprocess.STDOUT)
        passed = result.returncode == 0 and marker in console.read_text(encoding='utf-8', errors='replace')
        changed = [str(p) for p in sources if digest(p) != before[str(p)]]
        if changed:
            passed = False
        state = status['stages'][name]
        state.update(running=False, passed=passed, returncode=result.returncode, changed_inputs=changed)
        if passed:
            state['output_sha256'] = {p: digest(output / p) for p in products}
        save()
        if not passed:
            raise RuntimeError('stage failed; inspect ' + str(console))
        print('PASS', name, flush=True)
    status['completed'] = True
    save()
    print('PASS FULL_BOARD_IMPLEMENTATION', output, flush=True)


if __name__ == '__main__':
    main()
