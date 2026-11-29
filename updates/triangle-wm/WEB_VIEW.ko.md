# 실시간 웹 화면에서 시점 조절

`http://127.0.0.1:8770/`에서 보드의 HDMI를 보면서 시점을 바꿀 수 있다. 2026-11-29 실제 보드와 브라우저에서 확인했다.

## 조작

- HDMI 화면을 드래그해 둘러본다.
- 좌우·상하 슬라이더를 움직이거나 각도를 직접 입력한다. 좌우는 −180~180°, 상하는 −85~85°, 단위는 0.25°다.
- 보기 버튼은 선택한 간격인 1°·5°·15°씩 시점을 바꾼다.
- **정면 · 0° / 0°**는 보는 방향을 기본 정면으로 돌린다.
- **Home**은 홈 창을 현재 시선 중앙으로 가져온다. 정면 복귀와 구분한다.
- 시점 조절 중에도 앱의 Home·방향키·Enter 버튼을 사용할 수 있다.
- **포인터 숨기기 / 포인터 보이기**로 보드의 포인터 점만 끄거나 켠다. 좌표 추적과 입력 처리는 유지한다. 브라우저의 마우스 커서와는 별개다.
- **Ctrl+C · 콘솔 복귀**를 누르면 시점 연결을 종료하고 콘솔 명령을 실행할 수 있다. 다시 시점을 조절하면 연결을 복구한다. TTY 키 입력 시작은 기존 `boayo-input` 경로다.

각도 옆에는 마지막으로 적용한 시점과 보드 응답까지 걸린 시간을 표시한다. 슬라이더와 드래그 입력이 밀리면 중간 시점을 모두 재생하지 않고, 아직 보내지 않은 목표를 마지막 값으로 바꾼다. 보드에 이미 제출한 작업이 끝나면 최신 목표를 적용한다.

## 연결 방식

PC의 `board_monitor.py`만 UART와 캡처보드를 소유한다. 작은 `boayo-monitor-bridge`가 보드에서 UART 요청을 기존 보아요 제어 소켓으로 전달한다. 한 연결에서 `view_set`과 `input_nav`를 사용하므로 시점마다 진단 프로그램을 새로 실행하거나 TTY 앱을 반복해서 전환하지 않는다.

PC가 BWM1/CBOR 요청을 만들고 응답을 읽는다. 각도는 기존의 Q2 태그로 보낸다. 보드의 연결 도구는 바이트만 전달하며 실수나 JSON을 해석하지 않는다. 기존 WM·앱·커널·드라이버·FPGA는 이 기능 때문에 교체하지 않는다.

연결 도구가 SD에 없으면 PC에 준비한 실행 파일을 UART로 전송해 `/usr/bin/boayo-monitor-bridge`에 설치한다. 처음 한 번만 필요하다. 따라서 기존 SD 이미지로도 사용할 수 있다. 이후에는 같은 실행 파일로 바로 연결한다.

## 확인한 결과

- 실제 보드에서 `(8°, −4°)`로 바꾼 뒤 HDMI 영상이 이동하고 보드 응답의 좌표도 일치했다.
- 연속 요청 20개를 2번만 전송해 마지막 `(12.75°, 0.75°)`를 적용했다.
- 브라우저의 오른쪽 보기 버튼, 화면 드래그, 상하 각도 `−3.25°` 직접 입력, 정면 복귀가 동작했다.
- 기울어진 시점에서 Home을 눌러 홈이 중앙에 오는 것을 실제 화면으로 확인했다. 마지막에는 정면과 중앙 홈으로 돌려놓았다.
- Ctrl+C 뒤 콘솔 명령을 실행하고 다시 시점 연결을 복구했다.
- 연결이 유지된 요청의 응답은 관측값 약 0.48~1.17초였다. 첫 설치를 포함한 요청은 30.5초, 콘솔 복귀 뒤 재연결을 포함한 요청은 3.08초였다. 이 값은 PC·UART·WM 응답 시간이며 HDMI 캡처 완료나 광학 지연은 아니다. 제한된 표본의 관측 범위다.

원시 검사 결과와 캡처는 `evidence/web-view-20261129`와 [실보드 결과](results/web-view-board.json)에 보관한다. 웹의 표시 방식은 `tools/board_monitor.html`, 연결 처리는 `tools/board_monitor.py`, 보드 도구는 `tools/board_monitor_bridge.c`에 있다.

## 실행 파일 준비와 중계 실행

WSL에서 저장소 최상위 기준으로 실행한다.

```sh
cross=/var/tmp/haebancheon-userland-validation/buildroot/host/bin/riscv32-buildroot-linux-musl-
${cross}gcc -std=c11 -O2 -static -s -march=rv32ima_zicsr_zifencei -mabi=ilp32 updates/triangle-wm/tools/board_monitor_bridge.c -o /mnt/d/temp/haebancheon-keyboard-v16/boayo-monitor-bridge
```

Windows에서 중계 프로그램을 실행한다. 이미 켜 둔 중계를 재시작할 때는 웹에서 **Ctrl+C · 콘솔 복귀**를 누른 뒤 기존 중계를 종료한다. 같은 UART나 캡처보드를 사용하는 중계 프로그램을 동시에 실행하지 않는다.

```powershell
C:/Python313/python.exe updates/triangle-wm/tools/board_monitor.py --output D:/temp/boayo-view-control-20261129
```

기본 실행 파일 위치는 `D:/temp/haebancheon-keyboard-v16/boayo-monitor-bridge`다. `--view-bridge-source`로 지정할 때도 기존 전송 도구가 허용하는 이 개발 폴더 안의 파일을 사용한다. 보드 설치 위치는 `--view-bridge`로 바꿀 수 있다.

로컬 소켓 검사에서는 실제 연결 도구를 실행해 끊어서 도착한 요청, 음수·소수 각도, Home, 연결 유지, 정상 종료, 잘못된 프레임 거부를 확인한다.

```sh
gcc -std=c11 -O2 updates/triangle-wm/tools/board_monitor_bridge.c -o /var/tmp/triangle-refresh-v21/monitor-bridge-host
python3 updates/triangle-wm/tests/test_monitor_bridge.py /var/tmp/triangle-refresh-v21/host/triangle-boayo /var/tmp/triangle-refresh-v21/host/triangle-examples-host /var/tmp/triangle-refresh-v21/monitor-bridge-host
```
