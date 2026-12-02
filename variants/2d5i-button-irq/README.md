# 오륙도 2d5i · 버튼 입력 1개와 인터럽트

검증한 [2d5i SoC](../2d5i-page-fetch/README.md)에 **KEY1 입력 1개와 PLIC 7번**을 추가하는 후보입니다. 기존 보드 구성과 중단한 버튼 5개 개발본은 수정하지 않습니다. 보드 프로그래밍·플래시 기록·Linux 드라이버·SD 이미지 변경은 이번 범위에 포함하지 않습니다.

## 최소 구성

`KEY1 → 3단 동기화 → 눌림 이벤트 보관 → 허용 비트 → PLIC 7번 → 기존 CPU 외부 인터럽트`

- KEY1/K2, FPGA AB18, 뱅크 14, LVCMOS33. 기존 핀 확인 기록상 풀업 입력이며 누르면 0입니다. SYS_nRST는 그대로 유지합니다.
- 기존 `gen3_bosio_status` 안에 상태 비트를 넣습니다. **AXI-Lite 포트 수, 물리 주소 판별, 캐시 정책은 변경하지 않습니다.**
- 누름의 시작만 이벤트로 보관하며, 계속 누르는 동안 반복하지 않습니다. 놓임은 현재 입력 상태로 읽습니다.
- 이벤트는 읽어도 지워지지 않습니다. W1C와 새 눌림이 같은 클럭에 겹치면 새 이벤트를 남깁니다.
- 인터럽트 허용 비트는 리셋 후 0입니다. 허용한 이벤트를 확인 처리할 때까지 인터럽트를 유지합니다.
- 하드웨어 채터링 카운터와 이벤트 큐는 없습니다. 실제 키 입력에 연결할 때는 드라이버에서 인터럽트를 마스킹하고 입력이 안정된 뒤 확인·재허용하는 처리가 필요합니다. 여러 눌림은 한 이벤트 비트로 합쳐질 수 있습니다.
- 기존 SD·DMA·투영 인터럽트 1–6번을 유지합니다. PLIC 소스 수는 6→7이며 ID 폭은 모두 3비트입니다. CPU와 fabric 사이의 기존 인터럽트 동기화를 재사용합니다.

## 레지스터

기존 `0x10004000..0x1000401f` 상태 창을 그대로 사용합니다. 32비트 정렬 접근이며, 새 쓰기는 첫 번째 바이트의 쓰기 허용 신호가 켜진 경우에만 반영합니다.

| 오프셋 | 내용 | 접근 |
|---:|---|---|
| `0x00` | 기존 센서 허용 | 기존 유지 |
| `0x04` | 기존 센서 ready/error | 기존 유지 |
| `0x08` | 기존 ID `0x41584931` | 기존 유지 |
| `0x0c` | 버튼 상태 bit 0, 1=눌림 | 읽기 |
| `0x10` | 기존 투영 이벤트 | 기존 유지 |
| `0x14` | 눌림 이벤트 bit 0 | 읽기·W1C |
| `0x18` | 인터럽트 허용 bit 0 | 읽기·쓰기 |
| `0x1c` | 예약 | 기존처럼 오류 응답 |

Linux에서 실제 키로 쓰려면 장치 트리의 PLIC 소스 수를 7로 맞추고, 위 레지스터와 인터럽트를 처리하는 입력 드라이버를 연결해야 합니다. 눌림 인터럽트만 제공하므로 놓임 처리는 레벨 확인이나 소프트웨어 정책으로 구현합니다. 현재 커널·장치 트리·보아요 입력 앱은 변경하지 않았습니다.

## 현재 검증 결과

2026-12-02 상태 레지스터와 PLIC를 함께 단독 합성했습니다. 기존 2d5i의 같은 두 모듈을 같은 Vivado 2022.2·XC7A200T 조건으로 비교한 값입니다. **전체 SoC 증가량은 아닙니다.**

| 자원 | 기존 상태 블록 + PLIC 6개 | 버튼 포함 + PLIC 7개 | 증가 |
|---|---:|---:|---:|
| LUT | 299 | 384 | **85** |
| FF | 168 | 183 | **15** |
| BRAM / DSP | 0 / 0 | 0 / 0 | **0 / 0** |

단위 시뮬레이션 72개 검사에서 동기화, 계속 누르기, W1C 동시 이벤트, 바이트 쓰기, AXI 응답 지연, M/S PLIC 확인·완료, 기존 1–6번, 리셋을 확인했습니다. 실제 RV32 2d5i 코어와 16KiB L1 연결에서도 버튼 MMIO를 캐시하지 않는 접근, **M 외부 인터럽트 진입·7번 확인·이벤트 해제·완료·mret 복귀**를 확인했습니다. 전체 SoC 문법·래치·다중 드라이버·조합 루프 검사도 통과했습니다.

CPU 검사는 모의 메모리와 단일 클럭을 사용합니다. 실제 DDR, CPU 50MHz/fabric 100MHz 간 전송, 버튼 접점의 채터링과 실보드 동작은 이 시뮬레이션으로 검증한 것이 아닙니다. 로그의 5,528사이클은 검사 프로그램의 실행량이며 버튼 반응 시간으로 환산하지 않습니다.

### 전체 SoC 합성 결과

2026-12-02 **전체 SoC 합성·논리 최적화 통과**. 같은 `AreaOptimized_medium` 흐름의 기존 2d5i와 최적화 후 자원을 비교했습니다.

| 자원 | 기존 2d5i | 버튼 1개 + 인터럽트 | 증가 |
|---|---:|---:|---:|
| LUT | 111,158 | 111,170 | **12** |
| FF | 75,024 | 75,035 | **11** |
| BRAM | 103.5 tiles | 103.5 tiles | **0** |
| DSP | 62 | 62 | **0** |

논리 최적화 전에는 LUT 13개·FF 11개 증가였습니다. 단위 합성과 전체 설계에서는 최적화되는 문맥이 다르므로 단위 회로의 LUT 85개 증가를 전체 자원에 그대로 더하지 않습니다. 이 표는 같은 합성 단계끼리의 비교이며, 이전 배선 완료본의 LUT 109,240개와 직접 비교하지 않습니다.

- Vivado 오류·치명 경고: **0 / 0**.
- CDC Critical·Warning: **0 / 0**. 버튼 입력의 3단 동기화도 인식됐습니다.
- DRC Error·Critical Warning: **0 / 0**. 기존 MIG의 `BUFC-1` 4개와 `REQP-1709` 1개 경고는 유지됩니다.
- AB18·뱅크 14·LVCMOS33, 동기화 FF 3개·fabric 클럭·첫 두 단계의 단일 팬아웃 검사를 통과했습니다.
- 입력 파일 변경 없이 완료했고 `optimized.dcp`의 SHA-256은 `4aab973ee9a584b4fd4a31bda41a675abb17a95ba77dd9129d4da4a1f56abc02`입니다.

합성 타이밍 추정은 기존과 같았습니다. Setup WNS **+0.964ns**, TNS 0ns, hold WHS **−1.241ns**, THS −28.234ns입니다. 배선 전 추정에서의 음수 hold도 이전 결과와 같으며, 최종 hold 통과를 뜻하지 않습니다. 기존 2d5i는 이후 배치·배선을 거쳐 setup +0.074ns·hold +0.015ns가 됐습니다.

**추정 판단: 논리 자원 부족 때문에 버튼 1개가 막힐 가능성은 낮습니다.** 새 AXI 포트·주소 판별·BRAM·DSP가 필요 없고 전체 최적화 후 증가도 작습니다. 다만 기존 배선 완료본의 Slice 점유율은 97.14%, setup 여유는 0.074ns여서 배선 혼잡과 타이밍은 여전히 변수입니다. 버튼을 추가한 설계의 Slice 점유율과 최종 타이밍은 실제 배치·배선 전에는 확정하지 않습니다.

사용자 요청에 따라 **전체 SoC 합성·논리 최적화까지만** 실행했습니다. 배치·배선·비트스트림 생성·보드 적용은 하지 않았고 Vivado 실행도 종료됐습니다. 기존 CPU 50MHz·fabric 100MHz·설정 여유 0.300ns와 합성 단계의 DSP·핀·CDC·DRC 검사를 유지했습니다. 비동기 버튼 핀에서 첫 동기화 FF까지의 경로만 타이밍 검사에서 제외하며 나머지 경로는 정상 검사합니다.

첫 실행에서 XDC에 넣은 검사 구문 `if`가 지원되지 않는다는 경고가 발생해 해당 결과는 채택하지 않았습니다. 같은 검사를 별도 Tcl에 유지하고 XDC에는 제약만 남겨 새 폴더에서 합성했습니다. 최종 결과에는 치명 경고가 없습니다.

[기능·단위 합성 기록](validation/functional_result.json), [전체 합성 결과·자원 비교·입력 및 출력 해시](validation/board_result.json), [최종 자원](validation/board_optimized_utilization.rpt), [합성 타이밍](validation/board_synth_timing.rpt), [동기화](validation/board_optimized_cdc.rpt), [회로 규칙](validation/board_optimized_drc.rpt), [버튼 핀·동기화 검사](validation/board_synth_button_irq_audit.tsv)를 참고합니다.

## 재현

저장소 루트에서 Windows Python으로 독립 소스를 만듭니다. 기존 기준본의 외부 HDMI 원본과 합성된 MIG가 필요합니다.

```powershell
python variants/2d5i-button-irq/stage.py D:/temp/oryukdo-2d5i-button-irq/project
python scripts/prepare_current_hdmi.py --destination D:/temp/oryukdo-2d5i-button-irq/project/soc/board/vendor/digilent_rgb2dvi
```

WSL에서 검사합니다. Verilator와 기존 RV32 도구 모음, 공식 XPM이 필요합니다.

```sh
bash variants/2d5i-button-irq/validate.sh /mnt/d/temp/oryukdo-2d5i-button-irq/project
```

상태 블록과 PLIC의 단위 합성 비교:

```powershell
& D:/Xilinx2202/Vivado/2022.2/bin/vivado.bat -mode batch -nojournal `
  -source variants/2d5i-button-irq/board/synth_compare.tcl `
  -tclargs D:/temp/oryukdo-2d5i/project D:/temp/oryukdo-2d5i-button-irq/project D:/temp/oryukdo-2d5i-button-irq/unit-synth
```

전체 SoC 합성까지만 실행:

```powershell
python variants/2d5i-button-irq/implement_board.py `
  --project D:/temp/oryukdo-2d5i-button-irq/project `
  --mig D:/temp/oryukdo-2d5i/board/mig/kfb_bosio_mig.srcs/sources_1/ip/mig_7series_0/mig_7series_0.xci `
  --output D:/temp/oryukdo-2d5i-button-irq/implementation-synth-only --synth-only
```

재개할 때는 **`--synth-only`를 유지하고** 같은 명령에 `--resume`을 붙입니다. 입력·단계별 체크포인트 해시가 같을 때만 완료한 단계를 재사용합니다. 배치·배선은 후속 요청이 있을 때 별도로 수행합니다. 결과는 다음 명령으로 수집합니다. 합성만 완료한 기록의 `completed=false`는 전체 배선 완료를 뜻하지 않도록 유지한 값이며, 합성 성공 여부는 `stages.synth.passed`와 `requested_stages_completed`로 구분합니다.

```powershell
python variants/2d5i-button-irq/collect_board.py D:/temp/oryukdo-2d5i-button-irq/implementation-synth-only
```
