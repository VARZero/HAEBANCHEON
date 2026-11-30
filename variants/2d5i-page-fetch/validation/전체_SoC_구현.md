# 2d5i 전체 SoC 합성·배치·배선

기존 보드와 같은 **XC7A200T-FBG484-2**, CPU 50MHz·fabric 100MHz·HDMI pixel 74.25MHz 구성을 사용합니다. CPU 후보 외에 핀 배치·DDR 설정·HDMI 원본·타이밍 예외는 바꾸지 않습니다.

## 빌드 입력과 순서

소스는 `stage.py`가 만든 독립 빌드 폴더입니다. 기준 커밋은 `4727d52831c2e7a0fb19d73bba0e8952002bc55d`이고, 덮어쓴 파일은 후보의 RTL 4개뿐입니다. 실행 시 실제 입력 파일과 기준 해시를 대조합니다.

1. 고정된 Digilent HDMI 원본 11개를 준비하고 SHA-256 검사.
2. 보존한 `mig_a.prj`로 Vivado 2022.2 MIG 4.2 생성·합성.
3. `build_area_medium_synth.tcl`로 전체 SoC 합성과 최적화.
4. `place_only.tcl`로 DSP 파이프라인·핀·CDC 검사를 적용한 배치와 물리 최적화.
5. `prepare_board_fanout.tcl`이 실제 고 fanout 신호를 선택하고 기존 `prepare_output_fanout.tcl`의 검사·복제 정책을 그대로 실행.
6. `route_from_placed.tcl`로 배선과 최종 타이밍·DRC·CDC·SD I/O 검사.

검사를 통과한 경우에만 기존 Tcl이 비트스트림을 생성합니다. 보드 프로그래밍은 이 빌드에 포함하지 않습니다. 기준 비트스트림과 이전 배선 체크포인트는 재사용하거나 덮어쓰지 않습니다.

## 재현 명령

저장소 루트의 Windows PowerShell에서 실행합니다. 생성 폴더와 Vivado 경로는 환경에 맞춥니다.

```powershell
python variants/2d5i-page-fetch/stage.py D:/temp/oryukdo-2d5i/project
python scripts/prepare_current_hdmi.py `
  --destination D:/temp/oryukdo-2d5i/project/soc/board/vendor/digilent_rgb2dvi

& D:/Xilinx2202/Vivado/2022.2/bin/vivado.bat -mode batch -nojournal `
  -source D:/temp/oryukdo-2d5i/project/soc/board/build_mig.tcl `
  -tclargs D:/temp/oryukdo-2d5i/board/mig
# 종료 코드 0과 PASS KFB_BOSIO_MIG_IP를 확인한 다음 진행

python variants/2d5i-page-fetch/implement_board.py `
  --project D:/temp/oryukdo-2d5i/project `
  --mig D:/temp/oryukdo-2d5i/board/mig/kfb_bosio_mig.srcs/sources_1/ip/mig_7series_0/mig_7series_0.xci `
  --output D:/temp/oryukdo-2d5i/board/implementation
```

MIG 출력은 처음에는 비어 있어야 합니다. `implement_board.py`는 단계별 로그·입력 및 출력 SHA-256·진행 상태를 `implementation.json`에 기록합니다. 입력과 이미 통과한 체크포인트가 그대로라면 `--resume`으로 중단한 단계부터 이어갈 수 있습니다. 실패한 단계의 출력도 원인 검토를 위해 보존합니다.

## 결과

**2026-11-30 착수, 2026-12-01 전체 합성·배치·배선·비트스트림 생성 통과.** 보존한 보드 기준본과 별도로 만든 2d5i 후보입니다. 후속 [UART 실보드 검증](실보드.md)에서 기존 OpenSBI·Linux 부팅과 CPU·가상 메모리 검사를 통과했습니다. HDMI 실제 영상과 입력→영상 응답 지연은 미검증입니다.

| 최종 배선 결과 | 값 |
|---|---:|
| CPU / fabric / HDMI pixel | 50 / 100 / 약 74.25MHz |
| Setup WNS / TNS | **+0.074ns / 0ns** |
| Hold WHS / THS | **+0.015ns / 0ns** |
| LUT / FF | 109,240 / 75,012 |
| Slice | 32,688 / 33,650 · **97.14%** |
| BRAM / DSP | 103.5 tiles / 62 |
| 완전히 배선된 net | 167,438 / 167,438 |
| 배선 오류 | 0 |
| CDC Critical / Warning | 0 / 0 |
| DRC Error / Critical Warning | 0 / 0 |
| Gray pointer 타이밍·skew 검사 | 68비트 통과 |
| SD pad·phase 타이밍 검사 | 통과 |

CPU·fabric의 기존 **0.300ns setup uncertainty**를 유지했습니다. 검사 조건이나 타이밍 예외를 완화하지 않았고, 추가 배선 전략으로 전환하지 않았습니다. 실제 `route_design` 소요 시간은 **1시간 23분 2초**였습니다. 혼잡 때문에 오래 걸렸지만 기본 배선 반복으로 수렴했습니다.

DRC에는 기존 보존 구현과 같은 MIG 관련 Warning 5개(`BUFC-1` 4개, `REQP-1709` 1개)가 남습니다. CDC에는 검토된 동기화 Info 항목만 있습니다. Slice 점유율이 높고 타이밍 여유가 작으므로, 후속 RTL 변경은 새 배선 결과로 다시 판단해야 합니다. 배치 리포트의 97.72%는 당시 제외된 200개 Slice를 뺀 33,450개 기준이고, 최종 리포트의 97.14%는 전체 33,650개 기준입니다. 사용량은 둘 다 32,688개입니다.

### 생성 파일

- 배포용 복사본: `D:/temp/oryukdo-2d5i/HAEBANCHEON-2D5I-PAGE-FETCH.bit`
- 원본: `D:/temp/oryukdo-2d5i/board/implementation/route/ORYUKDO-Gen3-BOSIO-KFB.bit`
- SHA-256: `c3e9598bd259c83d0dde78bf3db9e3f1dfc2c20d19917c62be41b0de047696ef`
- 크기: 6,368,981 bytes
- 최종 체크포인트: `D:/temp/oryukdo-2d5i/board/implementation/route/routed.dcp`

두 비트스트림 파일의 해시가 같음을 확인했습니다. `--resume`으로 입력·체크포인트·비트스트림 해시를 다시 대조했고, 재합성 없이 모든 완료 단계가 재사용됨을 확인했습니다. 최초 실보드 검사에서는 JTAG로 임시 적용했습니다. 이후 부팅 플래시에도 새 2d5i를 기록하고 전체 재읽기 비교와 저장 이미지 직접 부팅을 확인했습니다. [플래시 기록·검증](플래시_부팅.md).

### 보존한 근거

- [결과·입력 및 출력 SHA-256](board_result.json)
- [최종 자원](board_route_utilization.rpt) · [최종 타이밍](board_route_timing.rpt)
- [연결 완료](board_route_status.rpt) · [클럭](board_route_clocks.rpt)
- [DRC](board_route_drc.rpt) · [CDC](board_route_cdc.rpt) · [bus skew](board_route_bus_skew.rpt)
- [최종 실행 로그와 PASS](board_route_log.log)

## 새 배치에서 달라진 신호 이름

기존 보드 스크립트의 복제 대상은 `system/bosio/output0/u_projector/E[0]`이었습니다. 이번 배치에서 이 이름은 연결 37개인 별도 신호로 남아 있어, 기존의 최소 연결 수 검사에서 중단됐습니다. 배치 체크포인트의 실제 fanout을 조회한 결과 출력 enable의 3,840개 연결은 `system/bosio/output0/u_display_transform/v1_reg_17[0]`에 있었습니다.

`prepare_board_fanout.tcl`은 원래 스크립트의 대상 이름 한 곳만 이 관측값으로 교체합니다. 최소 연결 512개·단일 LUT 드라이버·복제 정책·DRC 검사 조건은 그대로입니다. RTL·파이프라인·핀·클럭·타이밍 예외는 변경하지 않습니다. 기존 대상에서 멈춘 로그와 관측 리포트도 빌드 폴더에 보존합니다.
