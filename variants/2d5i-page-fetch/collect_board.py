"""전체 보드 구현 결과와 리포트를 검증 문서 폴더에 보존한다."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent


def resources(path):
    text = path.read_text(errors='replace')
    names = {'luts': r'Slice LUTs\*?', 'flip_flops': 'Slice Registers', 'slices': r'Slice(?:\*)?',
             'bram_tiles': 'Block RAM Tile', 'dsps': 'DSPs'}
    result = {}
    for key, label in names.items():
        match = re.search(r'\|\s*' + label + r'\s*\|\s*([\d.]+)\s*\|', text)
        if match:
            result[key] = float(match.group(1)) if '.' in match.group(1) else int(match.group(1))
    return result


def timing(path):
    text = path.read_text(errors='replace')
    match = re.search(r'^\s*(-?[\d]+\.\d+)\s+(-?[\d]+\.\d+)\s+\d+\s+\d+\s+'
                      r'(-?[\d]+\.\d+)\s+(-?[\d]+\.\d+)\s+\d+\s+\d+', text, re.M)
    if not match:
        raise ValueError('timing summary not found: ' + str(path))
    return dict(zip(('setup_wns_ns', 'setup_tns_ns', 'hold_whs_ns', 'hold_ths_ns'), map(float, match.groups())))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('implementation', type=Path)
    ap.add_argument('--output', type=Path, default=HERE / 'validation')
    args = ap.parse_args()
    root = args.implementation.resolve()
    status = json.loads((root / 'implementation.json').read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    result = dict(configuration=status['configuration'], part=status['part'],
                  updated_utc=status.get('updated_utc'),
                  completed=status['completed'], board_tested=False,
                  stages=status['stages'], reports={}, measurements={},
                  input_sha256=status['input_sha256'])
    route_directory = status.get('route_directory', 'route')
    result['route_directory'] = route_directory
    result['previous_attempts'] = status.get('previous_attempts', [])
    files = {
        'synth_utilization': 'synth/synth_utilization.rpt',
        'optimized_utilization': 'synth/optimized_utilization.rpt',
        'synth_timing': 'synth/synth_timing.rpt',
        'optimized_cdc': 'synth/optimized_cdc.rpt',
        'optimized_drc': 'synth/optimized_drc.rpt',
        'placed_utilization': 'place/placed_utilization.rpt',
        'placed_timing': 'place/placed_timing.rpt',
        'fanout_utilization': 'fanout/utilization.rpt',
        'fanout_timing': 'fanout/timing.rpt',
        'fanout_drc': 'fanout/drc.rpt',
        'fanout_target': 'fanout/target.txt',
        'fanout_observed': '../fanout-inspection/fanout.rpt',
        'fanout_connectivity': '../fanout-inspection/connectivity.txt',
        'fanout_legacy_target_log': 'fanout-legacy-target.log',
        'route_utilization': 'route/utilization.rpt',
        'route_timing': 'route/timing_routed.rpt',
        'route_status': 'route/route_status.rpt',
        'route_drc': 'route/drc.rpt',
        'route_cdc': 'route/cdc.rpt',
        'route_clocks': 'route/clocks.rpt',
        'route_bus_skew': 'route/bus_skew.rpt',
        'route_waivers': 'route/waivers.rpt',
        'route_gray_paths': 'route/gray_paths.tsv',
        'route_sd_pad_registers': 'route/sd_pad_registers.tsv',
        'route_log': 'route.log',
    }
    for name, relative in files.items():
        if relative.startswith('route/'):
            relative = route_directory + relative[5:]
        source = root / relative
        if not source.exists():
            continue
        destination = args.output / ('board_' + name + source.suffix)
        shutil.copyfile(source, destination)
        result['reports'][name] = dict(file=destination.name, sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        if 'utilization' in name:
            result['measurements'][name] = resources(source)
        elif name.endswith('timing'):
            result['measurements'][name] = timing(source)
    route = status['stages'].get('route', {})
    result['route_passed'] = route.get('passed', False)
    bitstream = root / route_directory / 'ORYUKDO-Gen3-BOSIO-KFB.bit'
    result['bitstream_generated'] = bitstream.exists()
    if bitstream.exists():
        result['bitstream'] = dict(path=str(bitstream), sha256=hashlib.sha256(bitstream.read_bytes()).hexdigest(), bytes=bitstream.stat().st_size)
    if status['completed']:
        routed = result['measurements']['route_timing']
        if not result['route_passed'] or not bitstream.exists() or any(value < 0 for value in routed.values()):
            raise ValueError('implementation status disagrees with final timing/bitstream')
        log = (root / 'route.log').read_text(errors='replace')
        for marker in ('PASS KFB_BOARD_ROUTED_AUDIT', 'PASS NATIVE_SD_PAD_AND_PHASE_TIMING_AUDIT', 'PASS KFB_BOSIO_BOARD_ROUTE'):
            if marker not in log:
                raise ValueError('missing final audit marker: ' + marker)
        result['audits'] = dict(routed=True, native_sd_pad_and_phase=True,
                                gray_pointer_bits=int(re.search(r'gray_bits=(\d+)', log).group(1)))
    physical_path = args.output / 'physical_board_result.json'
    if physical_path.exists():
        physical = json.loads(physical_path.read_text(encoding='utf-8'))
        if physical.get('passed') and physical['candidate']['bitstream_sha256'] == result.get('bitstream', {}).get('sha256'):
            result['board_tested'] = True
            result['hdmi_tested'] = physical.get('hdmi_tested', False)
            result['physical_validation'] = dict(file=physical_path.name,
                                               sha256=hashlib.sha256(physical_path.read_bytes()).hexdigest(),
                                               scope=physical['scope'])
    (args.output / 'board_result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: result[key] for key in ('completed', 'route_passed', 'bitstream_generated', 'measurements')}, indent=2))


if __name__ == '__main__':
    main()
