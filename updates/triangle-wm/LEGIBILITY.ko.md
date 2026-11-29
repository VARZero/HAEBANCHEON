# 보아요 v20: 글자 가독성 개선

‘차분한 서재’의 배치를 유지하면서 글꼴을 개선했다. 기존 SD 이미지는 보존하고, 새 이미지는 `D:\temp\boayo-readable-v20\HAEBANCHEON-readable-v20.img`에 별도로 만든다. 버전은 `fixed-wm-readable-v20`, revision은 `v20`이다.

## 바뀐 점

- 큰 보아요 이름·시간·앱 제목은 16픽셀 글자를 두 배로 늘리는 대신, 32픽셀로 직접 만든 글자를 사용한다. ASCII 95자와 현재 큰 제목에 쓰는 한글 16자, 총 111자를 준비했다. 그 밖의 큰 글자는 16픽셀 글꼴을 확대하는 기존 대체 경로를 쓴다.
- UI 글꼴의 굵기를 500에서 600으로 높였다. 단색만 찍던 가장자리는 네 단계의 농도로 표시한다. 글자별 전체 범위를 읽어 기준선을 맞추므로, 기존의 고정된 자르기 영역에서 빠지던 아래 획과 영문 내림 획을 보존한다.
- 메모 글꼴은 10×18에서 12×20픽셀, 문자 칸은 12에서 14픽셀, 줄 간격은 20에서 23픽셀로 바꿨다. 한 화면에 26자·7줄 대신 22자·6줄을 표시한다. 읽기 쉬운 간격을 확보하고 클릭·커서·줄 접힘도 함께 맞췄다.
- 선택한 본문은 중간 농도까지 전경·배경색을 맞바꾼다. 버튼과 앱 이름의 포커스 표시는 유지한다. 저장 상태 색·행/열 표기·파일 저장 방식도 유지한다.

홈 창 크기와 S/B 색 정책, 이동 타일·크기 조절 미리보기, 최신 상태만 반영하는 갱신은 그대로다. 터미널의 54열·18줄 ASCII 셀은 이번 변경 범위에 넣지 않았다.

## 보드에서 하는 일

글꼴 계산과 가장자리 농도는 PC에서 미리 만든다. 보드는 정수로 글꼴 데이터를 읽고, 같은 색이 이어지는 구간을 묶어 채운다. 전경·배경 조합마다 필요한 중간 색 두 개만 처음 계산한 뒤 최근 8개 조합을 재사용한다. 픽셀마다 색을 탐색하거나 실수로 혼합하지 않는다. 앱 화면 버퍼는 기존 RGB332 360×240을 유지한다.

글꼴 데이터는 UI 755,520바이트와 메모 7,600바이트다. v19보다 총 396,148바이트 늘었다. 이는 글꼴 데이터 크기 차이이며 전체 실행 파일 크기나 실보드 메모리 사용량 측정은 아니다. 초기 로딩과 실제 글자 갱신 지연은 보드에서 확인해야 한다.

원본 Noto Sans KR와 SIL OFL 라이선스는 기존과 같다. UI는 `tools/generate_readable_ui_font.py`, 메모는 `tools/generate_document_font.py`로 생성한다. 생성 조건·원본 해시·결과 해시는 각 `src/*font_generated.json`에 기록한다. 예전 `generate_ui_font.py`는 1비트 글꼴을 만드는 이전 도구다.

## 검사와 이미지 제작

```sh
bash updates/triangle-wm/tools/validate_keyboard.sh /var/tmp/triangle-readable-v20/host
bash updates/triangle-wm/tools/build_fixed.sh /var/tmp/triangle-readable-v20/userland
TRIANGLE_IMAGE_PLATFORM=/var/tmp/triangle-keyboard-v16 python3 updates/triangle-wm/tools/package_fixed.py --build /var/tmp/triangle-readable-v20/userland --output /var/tmp/triangle-readable-v20/release --name HAEBANCHEON-readable-v20.img
python3 updates/triangle-wm/tools/test_keyboard_image.py --image /var/tmp/triangle-readable-v20/release/HAEBANCHEON-readable-v20.img --output /var/tmp/triangle-readable-v20/qemu --reference-app /var/tmp/triangle-readable-v20/host/triangle-examples-host
python3 updates/triangle-wm/tools/collect_design.py --build /var/tmp/triangle-readable-v20 --output /mnt/d/temp/boayo-readable-v20 --image /var/tmp/triangle-readable-v20/release/HAEBANCHEON-readable-v20.img
```

PC 검사에서는 제목이 실제 32픽셀 글꼴을 사용하는지, 네 단계 색과 본문 선택의 반전이 맞는지, ASCII의 모든 표시 글자가 남아 있는지, 확대된 문자 칸의 줄 접힘·클릭·선택·저장이 맞는지 확인한다. 기존 Home 단일 실행·현재 시선 재배치·앱 실행·TTY·SPI 모의 입력·실제 PTY 셸 검사도 함께 실행한다.

최종 이미지에서는 실제 RV32 커널·앱을 부팅하고 메모·설정·제어센터의 픽셀을 PC 기준과 비교한다. 결과는 `results/readable-v20.json`과 배포 폴더의 `validation.json`, `qemu-result.json`에 기록한다. Linux 6.12 커널과 기존 FPGA는 유지하며, 보드 접속·실제 HDMI·하드웨어 지연 검사는 하지 않는다.

2026-11-28 제작본은 PC 통합 검사 11항목, RV32 빌드·고정소수점 코어 검사, 최종 이미지 부팅 검사를 통과했다. 메모·설정·제어센터의 PC/RV32 픽셀 일치와 Home 단일 실행·현재 시선 재배치도 통과했다. 이는 에뮬레이터 검사이며 실제 HDMI에서의 가독성·지연 측정은 아니다.

## 2026-11-28 실보드 확인

사용자가 v20 이미지를 기록해 부팅한 보드에 COM4 UART와 USB HDMI 캡처로 연결했다. `/etc/triangle-wm-build.json`의 v20 버전과 실행 파일 해시 목록이 전달한 이미지의 기록과 일치했다. 보드에서 큰 실행 파일의 SHA-256을 다시 계산한 것은 아니다. 실제 HDMI는 케이블 재연결 뒤 정상으로 들어왔다.

Home 6회 반복과 홈 앱 중복 실행 뒤에도 PID 96·창 ID 1 하나를 유지했다. `(12°, 6°)`, `(-14°, -6°)`, `(0°, 0°)`에서 같은 홈을 현재 시선 중앙으로 가져왔다. 월드 좌표와 중앙 기준 영상의 일치를 함께 확인했다. Home이 출력 시점 자체를 바꾸는 동작은 넣지 않았다.

검사용 문서 `/tmp/boayo-v20-check-ee2b10cc.txt`로 본문 전체 선택의 반전, 선택 영역을 두 행·34자로 교체, 저장 버튼 변화, 실제 UART Enter 저장과 파일 내용을 확인했다. 사용자 기본 메모는 수정하지 않았다.

| 동작과 입력 경로 | 콘솔 명령 왕복 | 캡처에서 변화 확인 |
|---|---:|---:|
| 현재 시선 중앙으로 홈 호출, 실제 UART Home | 해당 없음 | 1.64–1.98초, 중앙값 1.81초 |
| 메모 본문 전체 선택, 콘솔의 앱 입력 명령 | 3.61초 | 6.49초 |
| 선택 문서를 두 행·34자로 교체, 콘솔의 앱 입력 명령 | 3.95초 | 7.51초 |
| 포커스된 저장 버튼 실행, 실제 UART Enter | 해당 없음 | 5.29초 |

Home은 세 시점에서 각각 한 번, 편집 동작은 각각 한 번 측정했다. Home 시간은 UART 전송 완료부터 중앙 기준 영상과 일치하는 새 캡처 세 개를 확인하기까지다. 본문·저장은 해당 영역에서 변화가 있는 새 캡처 세 개를 확인하기까지다. 본문 명령의 시작점은 PC에서 UART 명령 전송을 요청한 시각이므로, 진단 프로그램 실행·콘솔 명령 비용도 포함한다. 콘솔 왕복은 입력 수락 응답까지이며 화면 완료 시간이 아니다. 모두 USB 캡처와 폴링을 포함하고 광학 지연·순수 WM 시간은 아니다. ‘8×8 타일 갱신’ 기준은 사용하지 않았다.

최초 저장 검사는 회색 밝기 차이로 색 변화를 판정해 유효한 종료 시각을 얻지 못했다. RGB 채널 차이로 다시 측정한 5.29초만 기록했다. 실제 파일 저장은 두 검사 모두 확인했다.

### 남은 문제

2026-11-29 정정: 앞서 `background-loss-update.jpg`와 `background-loss-saved.jpg`를 배경 누락의 증거로 분류했지만 잘못된 판정이었다. 두 파일에는 흰 배경이 정상적으로 남아 있으며, RGB 세 채널이 모두 200보다 밝은 픽셀은 각각 578,920개와 579,036개다. 정상 화면의 약 579,000개와 같다. 따라서 ‘배경이 검게 사라졌고 전체 기하 갱신으로 복구됐다’는 설명은 철회한다. 사용자는 이 정정을 확인했고, 추가 실보드 검사에서도 누락을 재현하지 못했다. 누락을 고친 것으로 기록하지 않는다.

v20 저장 반응 5.29초는 유효한 측정이며, 작은 앱 이름의 가장자리도 실제 투영에서 거칠게 보인다. 저장 지연 개선은 이후 v21에서 따로 측정한다. [실보드 결과](results/readable-board.json)와 `evidence/readable-board-20261128`의 기존 파일명은 기록을 연결하기 위해 보존하되, `background-loss-*`라는 이름 자체를 누락의 근거로 사용하지 않는다.

검사 후 테스트 메모 창을 닫고 홈으로 복귀했다. WM PID 93과 홈 PID 96은 유지했고, 포인터 표시를 원래대로 켰다. 진단에서 잠깐 정지한 WM도 재개했다. TTY 키 입력과 `http://127.0.0.1:8770/`의 콘솔·HDMI 중계를 켜 뒀다. 보드의 설치된 프로그램·커널·FPGA는 교체하지 않았으며 PC 중계 도구의 UART 재연결 대기와 콘솔 줄 표시만 개선했다.
