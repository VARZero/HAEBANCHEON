# 버튼 비트스트림 작업 재개 메모

**최신 상태 — 2026년 11월 27일 01:17 KST:** 사용자가 새 버튼용 비트스트림 작업을 중지하고 외부 리모컨 방식을 검토하기로 했다. 당시 실행 중인 이 작업의 Vivado 4개를 명령행으로 확인한 뒤 모두 종료했다. 자동으로 재개하지 않는다. 새로 배포 가능한 비트스트림은 없으며, 가장 좋은 전체 배선 완료본은 `routed-tns-refine/routed.dcp`의 설정 −0.100ns·유지 +0.014ns다. 중지 시점 기록과 해시는 빌드 루트의 `stopped-state-20261127.json`에 있다. 아래 내용은 과거의 실행 및 재개 기록이다.

2026년 11월 26일 00:36 KST, 사용자 요청으로 빌드 계산을 중지했다. 자동으로 재개하지 않는다. 보드에는 접속하거나 프로그램하지 않았다. **배포 가능한 새 비트스트림은 아직 없다.**

## 완료한 검증

- KEY1–5 핀: AB18·Y18·Y19·U17·U18, 뱅크 14, LVCMOS33.
- 단위·버스 검사 299건, 실제 RV32 코어의 MMIO·PLIC 7번 접근, 기존 버스 검사 세 시드와 전체 SoC 연결 검사 통과.
- 전체 배선 결과에서 버튼 5개와 동기화 레지스터 15개, 동기화 단계 사이의 설정·유지 시간 검사 통과.
- 전체 보드·SD·CDC·DRC·배선 완료 검사도 통과했지만, 전체 설정 시간이 부족해 비트스트림 생성은 차단됐다.
- CPU 50 MHz·패브릭 100 MHz·기존 0.3 ns 설정 여유를 유지했다. Linux 입력 드라이버, 보아요 기능 연결, SD 이미지는 이번 작업에서 바꾸지 않았다.

## 저장한 위치

빌드 루트는 `D:/temp/haebancheon-board-buttons`다. 소스는 `source`, 입력 해시는 `full-build-inputs.json`, 중지 시점의 파일 목록과 해시는 `paused-state.json`에 있다. 저장소의 기존 WM·앱 변경 사항도 보존했다. 커밋·푸시는 하지 않았다.

| 결과 | 저장 위치 | 상태 |
|---|---|---|
| 전체 합성 | `full-synth/optimized.dcp` | 통과, 재합성 불필요 |
| 첫 전체 배선 | `full-route/routed.dcp` | 설정 −0.227 ns, 유지 +0.014 ns; 버튼·보드·SD 검사 통과 |
| 추가 최적화 완료본 | `postopt-2/routed.dcp` | 설정 **−0.165 ns**, 유지 **+0.014 ns**; 전체 배선·검사 통과, 설정 시간 미달 |
| 세 번째 최적화 | `postopt-3-console.log` | 중지 직전 추정 설정 −0.125 ns; **이 중간 계산은 체크포인트로 저장되지 않음** |
| 혼잡 완화 배치 | `spread-place/placed_optimized.dcp` | 배선 전 설정 +0.320 ns; 최종 타이밍 판정 아님 |
| 측정한 제어 신호 10개 구동 분산 | `spread-fanout/fanout_optimized.dcp` | LUT 89개 복제, 회로 규칙 검사 통과; RTL·파이프라인 변경 없음 |
| 새 배치의 배선 | `spread-route-console.log` | Global Iteration 0에서 중지; 최종 배선 체크포인트 없음 |

각 단계의 `*-console.log`와 보고서는 그대로 남겼다. 중간 계산을 중지했으므로 **마지막으로 완료된 체크포인트부터** 이어간다.

기존 SD4 배선 체크포인트 재사용은 배치 후 설정 −8.581 ns로 나빠져 제외했다. `incremental-place/placed.dcp`와 로그는 보관했다. `ExploreArea`는 LUT가 121,012개에서 122,366개로 늘어 채택하지 않았다. `area-opt`에 비교 결과가 있다.

## 재개 순서

사용자의 재개 요청 이후에만 실행한다. 기존 로그를 덮어쓰지 않도록 새 결과 폴더를 사용한다.

```powershell
# 새 배치와 구동 분산 결과에서 최종 배선을 다시 시작한다.
& D:/Xilinx2202/Vivado/2022.2/bin/vivado.bat -mode batch -notrace -nojournal -nolog -source D:/temp/haebancheon-board-buttons/source/soc/board/route_spread_from_placed.tcl -tclargs D:/temp/haebancheon-board-buttons/spread-fanout/fanout_optimized.dcp D:/temp/haebancheon-board-buttons/spread-route-resume-1 *> D:/temp/haebancheon-board-buttons/spread-route-resume-1-console.log

# 필요하면 마지막 전체 배선 완료본의 물리 최적화도 이어간다.
& D:/Xilinx2202/Vivado/2022.2/bin/vivado.bat -mode batch -notrace -nojournal -nolog -source D:/temp/haebancheon-board-buttons/source/soc/board/finish_routed.tcl -tclargs D:/temp/haebancheon-board-buttons/postopt-2/routed.dcp D:/temp/haebancheon-board-buttons/postopt-resume-1 *> D:/temp/haebancheon-board-buttons/postopt-resume-1-console.log
```

최종 설정·유지 시간, 배선 완료, 보드·SD·버튼 검사와 CDC·DRC를 모두 통과해야 한다. 주파수·설정 여유·검사 기준을 낮춰 통과시키지 않는다. `collect_bitstream.py`로 보고서와 입력 해시를 확인한 뒤에만 `release/HAEBANCHEON-KFB-BUTTONS-v1.bit`와 `results/bitstream.json`을 만든다. 이후 한국어 README의 완료 상태를 갱신한다. 보드 실물 검증은 별도다.

## 11월 26일 저녁 재개 후 상태

사용자의 재개 요청으로 21:22 KST부터 계산을 이어갔다. 중지 당시 체크포인트 7개와 소스 146개·외부 IP의 해시를 확인했다. 이후 추가한 빌드 도구 3개를 포함해 현재 입력 기록은 149개이며, 원래 146개 소스와 외부 IP는 그대로다. 중지 당시 입력 기록은 `history/pause-20261126-0036`에 원본 해시와 함께 보관했다.

- `postopt-resume-1/routed.dcp`: 추가 물리 최적화 완료. 설정 −0.110 ns, 유지 +0.014 ns. 보드·SD·버튼 검사는 통과했지만 설정 시간 미달로 비트스트림을 만들지 않았다.
- `routed-tns-refine/routed.dcp`: 위 결과의 타이밍 정리와 추가 최적화 완료. 설정 **−0.100 ns**, 유지 **+0.014 ns**, 위반량 합계 −2.819 ns. 나머지 검사는 통과했다. 현재 가장 좋은 전체 배선 완료본이다.
- `current-ref-route`: 버튼 회로가 포함된 이번 설계의 `postopt-2/routed.dcp`를 기준으로, 제어 신호 9개를 나눈 `current-ref-fanout/fanout_optimized.dcp`를 증분 배치·배선하는 중이다. 초기 셀 재사용률 99.96%, 배선 재사용률 99.90%, 실제 배치 후 셀 재사용률 99.77%다. 로그는 `current-ref-route-console.log`다.
- `spread-route-resume-1`: 다른 배치 방식의 전체 배선도 계속 계산 중이다. 로그는 같은 이름의 `*-console.log`다.
- `ce-control-fanout-v2/fanout_optimized.dcp`: 실제 최악 경로의 조합 논리 `p_374_in`·`p_347_out`만 나눈 수정본이다. LUT 14개가 추가됐고 회로 규칙 검사를 통과했다. 동기화 레지스터·클럭·파이프라인은 바꾸지 않았다.

`current-ref-route`가 여전히 타이밍에 미달하면, **그 전체 배선 체크포인트가 완전히 저장된 뒤** 이를 참조해 위 LUT 14개 수정본을 `route_current_incremental.tcl`로 이어 배선한다. 두 결과는 제어 신호 9개를 나눈 부분이 공통이므로, LUT 14개만 추가로 처리할 수 있다. 기존 `postopt-2`를 다시 참조하면 이미 처리한 큰 변경 영역을 반복하게 된다. 메모리 사용량을 고려해 무거운 배선을 더 늘려 동시에 실행하지 않는다.

증분 배치 도구는 `set_clock_uncertainty`를 무시하라는 경고를 내지만, 이 옵션은 적용하지 않았다. 0.3 ns 설정 여유를 유지하고 최종 제약 파일에서도 확인해야 한다. 소수 신호만 배선을 해제한 상태에서 강제 구동 회로 복제를 시도한 별도 검사는 Vivado 2022.2가 지원하지 않아 제외했다. 원본 체크포인트에는 영향을 주지 않았다.

추가로 실제 `or_l1_cpu`를 사용하는 CPU 검사를 통과했다. 버튼 MMIO 읽기 6회·쓰기 2회가 단발 전송임을 확인했고, 32바이트 캐시라인 채움 5회와 PLIC 7번 확인·완료를 검사했다. 기본 CPU 연결도 다시 통과했다. 하드웨어 소스 42개가 비트스트림 입력과 동일한지 해시를 대조했다. 결과는 `results/l1-validation.json`에 있다. 이 검사는 별도 `/var/tmp/haebancheon-board-buttons-l1`에서 실행했으며, 진행 중인 Vivado 소스·합성 결과에는 영향을 주지 않았다.

23:49 KST에는 `ce-baseline-route`도 시작했다. `ce-baseline-fanout/fanout_optimized.dcp`는 큰 제어 신호 9개를 분산하기 전의 `full-fanout`에서 위 조합 논리 두 곳만 나눈 결과다. LUT 14개 추가와 회로 규칙 검사를 통과했다. 이를 같은 기반의 `routed-tns-refine/routed.dcp`와 짝지으면 큰 신호의 변경 영역을 다시 배선할 필요가 줄어든다. `ce-control-fanout-v2`와는 참조 체크포인트가 다르므로 혼용하지 않는다. 기존 두 계산은 유지했다. CPU 검사 빌드가 끝난 뒤 여유 메모리를 확인하고 두 스레드로 실행했으며, 더 이상의 병렬 빌드는 시작하지 않는다. 이 결과도 최종 배선·타이밍·전체 검사를 통과해야 한다.

## 11월 27일 추가 조사

01:13 KST, 도구의 공식 내장 도움말에서 `route_design -eco`와 `-preserve`의 지원과 동작을 확인했다. 완료된 배선을 보존하고 변경된 연결만 배선하는 `route_eco_preserved.tcl`을 추가했다. 회로·클럭·예외·검사 기준은 바꾸지 않았다. 입력은 `ce-baseline-route/placed.dcp`이며, 새 전체 배치와 배치 후 물리 최적화를 반복하지 않는다. 기존 DSP 파이프라인 보호와 최종 타이밍·보드·SD·버튼 검사는 그대로 적용한다.

이 실행은 `ce-preserved-eco-route`와 같은 이름의 콘솔 로그에 기록한다. 원래 세 계산을 유지한 채, 여유 메모리 약 11GB를 확인한 뒤 두 스레드로 추가했다. 기존 문단의 동시 실행 제한을 이후 메모리 상황과 국소 배선 지원 확인을 근거로 조정한 것이다. 더 이상의 실행은 추가하지 않는다. 현재 입력 기록은 도구 한 개가 늘어 **150개**다. 직전 149개 입력과 소스 기록 원본은 `history/before-preserved-eco-20261127`에 보관했고, 원래 소스 149개와 외부 IP의 해시가 그대로인지 대조했다. 도구 도움말은 `help-local-eco.log`에 있다. 이 경로 역시 통과가 확인되기 전에는 배포하지 않는다.
