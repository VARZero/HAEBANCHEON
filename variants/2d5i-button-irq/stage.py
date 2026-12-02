"""2d5i 기준본에 GPI 1개와 PLIC 7번만 추가한 독립 빌드 소스를 만든다."""
import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name('2d5i-page-fetch')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('기준 소스 문맥 불일치: ' + old[:80])
    return text.replace(old, new, 1)


def stage(output):
    output = Path(output).resolve()
    load('button_parent_stage', PARENT / 'stage.py').stage(output)
    info = json.loads((output / 'cpu-candidate-stage.json').read_text(encoding="utf-8"))
    changes = {}

    def write(relative, text):
        p = output / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode('utf-8'))
        changes[relative] = hashlib.sha256(p.read_bytes()).hexdigest()

    for source in (HERE / 'overlay').rglob('*'):
        if source.is_file():
            write(source.relative_to(HERE / 'overlay').as_posix(), source.read_text(encoding="utf-8"))
    p = 'soc/bosio/gen3_bosio_soc.sv'
    text = (output / p).read_text(encoding="utf-8")
    text = replace_once(text, 'input wire sd_irq,dma_irq,', 'input wire sd_irq,dma_irq,button_n,')
    text = replace_once(text, 'wire [1:0] projection_irq;', 'wire [1:0] projection_irq;\n    wire button_irq;')
    text = replace_once(text, '#(.SOURCES(6)) plic', '#(.SOURCES(7)) plic')
    text = replace_once(text, '.sources({projection_irq,extra_dma_irq,dma_irq,sd_irq})', '.sources({button_irq,projection_irq,extra_dma_irq,dma_irq,sd_irq})')
    text = replace_once(text, '.sensor_enable,.sensor_ready,.sensor_error,.projection_irq);', '.sensor_enable,.sensor_ready,.sensor_error,.projection_irq,.button_n,.button_irq);')
    write(p, text)
    p = 'soc/board/gen3_kfb_bosio.sv'
    text = (output / p).read_text(encoding="utf-8")
    text = replace_once(text, 'rst_n,uart_rx,output wire', 'rst_n,uart_rx,button_n,output wire')
    text = replace_once(text, '.sd_irq,.dma_irq,.cpu_clk', '.sd_irq,.dma_irq,.button_n,.cpu_clk')
    write(p, text)
    p = 'soc/board/build_board.tcl'
    text = (output / p).read_text(encoding="utf-8")
    text = replace_once(text, '{kfb.xdc sd.xdc peripherals.xdc}', '{kfb.xdc sd.xdc peripherals.xdc button_irq.xdc}')
    text = replace_once(text, 'puts "PASS KFB_BOSIO_BOARD_SYNTHESIS"', 'source $here/audit_button_irq.tcl\nputs "PASS KFB_BOSIO_BOARD_SYNTHESIS"')
    write(p, text)
    p = 'soc/board/route_board.tcl'
    text = (output / p).read_text(encoding="utf-8")
    text = replace_once(text, 'source $here/audit_sd_io.tcl', 'source $here/audit_sd_io.tcl\nsource $here/audit_button_irq.tcl')
    write(p, text)
    for name in ('button_irq.xdc', 'audit_button_irq.tcl'):
        write('soc/board/' + name, (HERE / 'board' / name).read_text(encoding="utf-8"))
    for source in (HERE / 'tests').glob('*'):
        if source.is_file():
            shutil.copyfile(source, output / 'soc/tests' / source.name)
    # The unchanged SoC regressions run with the optional physical button released.
    for p in (output / 'soc/tests').glob('*.sv'):
        text = p.read_text(encoding="utf-8")
        if 'gen3_bosio_soc ' in text and '.button_n(' not in text:
            text, count = re.subn(r'(gen3_bosio_soc\s+\w+\s*\()', r"\1.button_n(1'b1),", text)
            if count != 1:
                raise ValueError('SoC 테스트 인스턴스 문맥 불일치: ' + str(p))
            p.write_bytes(text.encode('utf-8'))
    info['parent_configuration'] = info['configuration']
    info['configuration'] = '2d5i-button-irq'
    info['overrides'] = {k.replace('\\', '/'): v for k, v in info['overrides'].items()}
    info['overrides'].update(changes)
    info['button'] = dict(count=1, pin='AB18', active_low=True, plic_source=7,
                          mmio_base='0x10004000', level_offset=12, pending_w1c_offset=20,
                          enable_offset=24, hardware_debounce=False, new_axi_ports=0)
    (output / 'button-candidate-stage.json').write_text(json.dumps(info, indent=2) + '\n')
    print('STAGED', info['configuration'], output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    stage(parser.parse_args().output)
