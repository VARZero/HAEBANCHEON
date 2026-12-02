"""전체 보드 리포트와 같은 단계의 기존 2d5i 자원 차이를 보존한다."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name('2d5i-page-fetch')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('implementation', type=Path)
    parser.add_argument('--output', type=Path, default=HERE / 'validation')
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location('button_board_collect', PARENT / 'collect_board.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.argv = [str(PARENT / 'collect_board.py'), str(args.implementation), '--output', str(args.output)]
    module.main()
    output = args.output
    result = json.loads((output / 'board_result.json').read_text())
    status = json.loads((args.implementation / 'implementation.json').read_text())
    result['requested_scope'] = status.get('requested_scope', 'full-board')
    result['requested_stages_completed'] = status.get('requested_stages_completed', status['completed'])
    if result['configuration'] != '2d5i-button-irq':
        raise ValueError('candidate configuration mismatch')
    baseline_path = PARENT / 'validation/board_result.json'
    baseline = json.loads(baseline_path.read_text())
    comparison = {}
    for stage, after in result['measurements'].items():
        if 'utilization' not in stage or stage not in baseline['measurements']:
            continue
        before = baseline['measurements'][stage]
        comparison[stage] = dict(baseline=before, candidate=after,
                                 delta={k: after[k] - before[k] for k in after if k in before})
    result['resource_comparison'] = comparison
    result['baseline_result_sha256'] = hashlib.sha256(baseline_path.read_bytes()).hexdigest()
    for stage in ('synth', 'route'):
        path = args.implementation / stage / 'button_irq_audit.tsv'
        if path.exists():
            name = 'board_' + stage + '_button_irq_audit.tsv'
            shutil.copyfile(path, output / name)
            result['reports'][stage + '_button_irq_audit'] = dict(file=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    result['button'] = dict(count=1, pin='AB18', plic_source=7, new_axi_ports=0, hardware_debounce=False)
    result['hardware_tested'] = False
    result['board_programmed'] = False
    result['linux_driver_added'] = False
    result['sd_image_modified'] = False
    (output / 'board_result.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print(json.dumps(comparison, indent=2))


if __name__ == '__main__':
    main()
