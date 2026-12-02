"""기존 2d5i 검사 조건을 유지해 단일 버튼 후보의 전체 보드를 구현한다."""
import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parent.with_name('2d5i-page-fetch') / 'implement_board.py'
spec = importlib.util.spec_from_file_location('button_board_implementation', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
if __name__ == '__main__':
    module.main(configuration='2d5i-button-irq', stage_manifest='button-candidate-stage.json', reject_critical_warnings=True)
