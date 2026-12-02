# 해반천 삼각 타일 WM

**앱 개발용 SDK 1.0**: 보드 내장 GCC·G++·Python 3에서 같은 창·한글·버튼·입력·부분 갱신 API를 사용한다. [한국어 사용 설명서](sdk/README.md)에 설치, 첫 앱, C/C++/Python 예제, S/B 색, Q2 각도, 접수와 화면 완료, 홈 등록, 오류 대처를 정리했다. SDK 설치는 WM 재시작을 요구하지 않는다.

[SDK 구조와 검증 기록](SDK.ko.md)에는 실제 HDMI 화면, 키 입력, 바이트 비교, RV32 이미지 검사와 설치 과정의 차이를 정리했다.

2026-12-02 현재 보드에는 **v26 WM과 기본 앱**을 적용했다. 홈에서 앱을 열면 WM이 홈 중심에 배치하고 첫 콘텐츠 게시 후 홈을 숨긴다. Home 키로 같은 홈을 현재 시선 중앙에 다시 부른다. 실제 UART·HDMI에서 두 위치로 검사했다. 보드의 SDK 라이브러리는 기존 버전이다. [적용 범위와 실보드 확인](WINDOW_ACTIVATION.ko.md)을 참고한다.

**직사각형 콘텐츠 창 시험**도 보드에 적용했다. S색 스플래시·조작 프리뷰는 타일을 유지하고 준비된 콘텐츠 창만 사각형으로 표시한다. 중복 초기화를 없앤 최종 실보드 비교에서 주요 갱신·위치·크기 변경은 타일 모드보다 약 3~4% 느렸고 버튼 갱신은 거의 같았다. 현재는 rect 시험 모드이며 기본 시작값은 tile이다. [구조·표시 범위·측정 조건·결과](RECT_WINDOWS.ko.md)를 참고한다.

**크기 조절 버튼 추적**: 방향키와 포인터로 크기를 바꾸는 동안 S색 프리뷰의 오른쪽 아래 타일을 따라 버튼도 이동한다. 단색 배경 공유와 확정 시 한 번만 콘텐츠를 그리는 방식을 유지한다. [처리 방식과 검증](KEYBOARD_CONTROLS.ko.md#크기-조절-버튼의-위치).

**바깥 창 버튼의 키보드 조작**: 방향키로 닫기·이동·크기 조절을 선택한다. 이동·크기 조절에서 Enter로 시작하고 방향키로 프리뷰를 바꾼 뒤 Enter로 확정한다. Home은 취소하고 홈으로 돌아간다. [조작 방법과 검증](KEYBOARD_CONTROLS.ko.md).

웹 모니터는 최신 JPEG를 한 장씩 표시하도록 바꿔 내장 브라우저의 검은 영상 문제를 해결했다. 상태도 브라우저에 표시된 프레임을 기준으로 판단한다. [실시간 모니터 안내](KEYBOARD.ko.md#live-monitor). [74.4초 실보드 시연](DEMO_VIDEO.ko.md)에는 요청 시작부터 실제 USB HDMI 변화까지의 시간을 함께 기록했다. 영상은 홈 중심 배치 수정 전 촬영본이다.

최신 개발분은 **v26 앱 실행·창 활성화 정책의 WM 통합**이다. 실행 문맥·기본 위치·첫 콘텐츠 이후 홈 숨김·Home 복귀 우선순위를 WM이 처리하며, 기본 앱과 SDK는 요청만 보낸다. 구형 C·C++·Python 앱과 라이브러리를 그대로 연결한 PC 검사 및 RV32 교차 빌드를 확인했다. 보드의 SD 실행 파일을 교체하고 WM 재시작까지 확인했다. 새 SD 이미지와 전원 재인가 검사는 아직 하지 않았다. [구조·호환 범위·검증](WINDOW_ACTIVATION.ko.md)을 참고한다.

**v25 창 조작 반응 개선**은 이전 보드 적용분이다. 같은 버튼 모양을 재사용하고 최신 콘텐츠의 가림만 반영한다. 2026-12-01 같은 2d5i 보드에서 실제 창 이동은 1.35→0.98초, 겹친 창 이동은 2.24→1.42초로 줄었다. 검증한 WM을 보드에 설치했고 앱·입력 클라이언트·커널·FPGA는 유지했다. [구현·조건·실보드 비교](CONTROL_CACHE.ko.md), [원본·실행 파일 해시](results/control-cache-board.json)를 참고한다. 새 SD 이미지는 아직 만들지 않았다.

**v24 포커스된 창을 맨 앞으로 올리기**도 포함한다. 시선 중앙에 실제로 보이는 창을 선택해 맨 앞으로 올린다. 이미 앞에 있는 창에서는 순서 변경을 생략하고, 빈 배경에서는 마지막 포커스와 순서를 유지한다. 창 위치·크기는 바꾸지 않는다. 2026-11-29 실제 보드에서 겹친 설정창으로 전면화와 키 입력을 확인했고, 21.3초 동작 영상을 녹화했다. [동작·검증·영상](GAZE_RAISE.ko.md), [실보드 결과](results/gaze-raise-board.json), [이미지 검사](results/gaze-raise-v24.json)를 참고한다.

v23의 시선 포커스와 창 순서 유지 정책은 [이전 구현 기록](GAZE_FOCUS.ko.md), [이전 실보드 결과](results/gaze-focus-board.json)로 보존한다. v24부터는 포커스된 창의 순서를 맨 앞으로 변경한다.

**홈에서 실행한 앱의 위치**는 홈 창의 중심을 따른다. 홈을 띄운 뒤 시선을 바꾸어도 같은 위치에서 새 앱으로 전환한다. 콘솔에서 직접 실행한 앱은 현재 시선 중앙에 열린다. 첫 콘텐츠 게시 후 홈을 숨기고, Home을 누르면 같은 홈을 현재 시선 중앙으로 다시 가져온다. 실행 실패 때는 홈을 유지한다. [현재 동작과 v22 기록](WINDOW_ACTIVATION.ko.md), [이전 실보드 검사](results/view-launch-board.json), [이전 이미지 검사](results/view-launch-v22.json)를 참고한다.

**v21 메모 저장 반응 개선**도 유지한다. 실제 UART Enter부터 저장 버튼이 녹색으로 바뀐 새 HDMI 캡처 세 개를 확인하기까지, 기존 3회의 중앙값 **5.34초**에서 수정본 5회의 중앙값 **1.87초**로 줄었다. 저장 때 본문을 유지하고 버튼만 갱신하며, 화면 복사·변경 탐색·메시지 복사를 줄였다. [원인·수정·실보드 전후 비교](RESPONSIVENESS.ko.md), [실보드 결과](results/responsive-board.json), [이전 이미지 검사](results/responsive-v21.json)를 참고한다.

v20의 ‘배경 누락’은 정상 캡처를 잘못 분류한 판정으로 정정했다. 이번 기존·수정본 8회 검사에서도 흰 여백 303,232픽셀 중 검게 사라진 픽셀은 0개였다. 배경 버그를 고쳤다는 뜻은 아니다. [정정 기록](LEGIBILITY.ko.md#남은-문제)에 원본 캡처 확인 내용을 남겼다.

**v20 글자 가독성 개선**은 그대로 포함한다. ‘차분한 서재’ 배치, 제목용 32픽셀 글꼴, 네 단계 가장자리, 아래 획 보존, 더 큰 메모 본문을 유지한다. [v20 변경 내용](LEGIBILITY.ko.md)과 [이전 이미지 검사](results/readable-v20.json), `D:\temp\boayo-readable-v20\HAEBANCHEON-readable-v20.img`는 이전 버전 기록으로 보존한다.

[v19 차분한 서재](LIBRARY.ko.md)는 홈의 균등한 큰 아이콘, 메모만 강조하는 색, 정돈한 제어센터를 적용한 이전 기록이다. [v19 검사 결과](results/library-v19.json)와 SD 이미지는 보존한다.

v18r1의 저장 상태·본문만 반전하는 선택·행/열 축약과 빈 선택 영역 수정도 포함한다. S/B 색은 앱이 명시한다. [메모 사용성 개선 기록](USABILITY.ko.md)과 [v18r1 검사 결과](results/usability-v18r1.json)는 이전 이미지 기록으로 보존한다. 아래 실보드 기록은 v17까지의 결과다.

**v17 디자인·한글 UI와 홈 단일 실행**은 이전 검증 기록이다. 큰 아이콘, 홈 전용 날짜·시간, 앱 목록 10초 자동 갱신, 현재 시선 중앙으로 홈 호출을 구현했다. 2026-11-28 사용자가 새 SD로 부팅한 보드에서 홈의 단일 실행·시선 중앙 배치를 UART와 HDMI로 확인했다. [v17 변경 내용과 검사](DESIGN.ko.md)를 참고한다.

v17 SD 이미지는 `D:\temp\boayo-design-v17\HAEBANCHEON-design-v17.img`다. 최종 이미지의 RV32 에뮬레이터 부팅·UI 검사와 별도로 [실보드 홈 검사](results/design-board.json)를 기록했다. [이미지 구성·검사 결과](results/design-v17.json)와 [제작 절차](DESIGN.ko.md#sd-이미지)를 참고한다.

실보드는 **`fixed-wm-gaze-raise-v24+apps-v22`** 구성이다. WM은 v24, 기본 앱은 v22이며 입력 앱·SDK·커널·FPGA는 기존 구성을 유지했다. 사용자가 새 메모를 저장하고 재시작을 승인한 뒤 교체했고, 검사 후 테스트용 설정창 두 개를 남겼다. 전체 새 SD 이미지의 버전은 `fixed-wm-gaze-raise-v24`이며 이 이미지 자체를 보드에서 다시 부팅한 것은 아니다. 아래 v17·v16c 설명과 시간은 이전 검증 기록이다. 한국어 문서를 기본으로 사용한다. [영문 원문](README_EN.md)은 참고용으로 보존한다.

**v16c 키 탐색과 `boayo-input`**을 실제 보드에 적용했다. TTY 앱을 실행하면 Home·방향키·Enter를 보아요에 전달한다. Home은 홈런처를 열거나 기존 홈 화면을 앞으로 가져오며, 대시보드는 홈의 아이콘으로 실행한다. 홈 화면 바깥에는 닫기·이동·크기 조절 버튼을 표시하지 않는다. 향후 ESP32용 SPI 입력도 같은 경로로 받는다. 기존 FPGA를 유지한 채 리눅스의 범용 UART·SPI·I²C 연결을 추가했다. 실제 UART 콘솔의 키 입력과 HDMI 화면을 확인했으며, 외부 SPI·I²C 장치와의 통신은 아직 검사하지 않았다. 실행 방법과 검증 범위는 [키보드·외부 리모컨 입력](KEYBOARD.ko.md)을 참고한다.

**v15 홈런처·제어센터·터미널**과 v14의 큰 창 조작 아이콘, 앱 입력, 텍스트 에디터·설정·대시보드도 포함한다. PC 검사와 RV32 이미지 부팅 검사를 통과했으며, 이번 보드 검사에서는 홈런처·대시보드·설정창·터미널을 확인했다. [홈런처·제어센터·터미널](DESKTOP_APPS.md)과 [공통 UI·기본 앱](UI_EXAMPLES.md)을 참고한다. 아래 v13 측정값은 이전에 보드에서 확인한 기록이며, 새 개발분의 성능을 뜻하지 않는다. v13 소스는 `6d343f6`에 보존돼 있다.

| 문서 | 내용 |
|---|---|
| [앱 SDK 사용 설명서](sdk/README.md) | SDK 1.0, 보드 내장 GCC·G++·Python, 전체 예제와 홈 등록 |
| [창 조작 준비 비용 개선](CONTROL_CACHE.ko.md) | v25 버튼 마스크 재사용, PC 검증, 같은 보드의 전후 비교 |
| [실보드 동작 영상](DEMO_VIDEO.ko.md) | 74.4초 실제 속도 시연, 요청→USB HDMI 계측 조건과 한계 |
| [포커스된 창을 맨 앞으로](GAZE_RAISE.ko.md) | v24 노출된 창 선택과 전면화, 안정성 검사, 실제 HDMI 영상 |
| [시선 중앙의 창 포커스](GAZE_FOCUS.ko.md) | v23 보이는 타일 소유 창 선택, 가림·배경·입력 전달 |
| [앱 실행 위치와 홈 전환](WINDOW_ACTIVATION.ko.md) | v26 WM 중앙 정책, 구형 앱·SDK 호환, 이전 보드 적용 기록 |
| [키보드·외부 리모컨 입력](KEYBOARD.ko.md) | v16c, 홈 복귀·홈 창 버튼 숨김, TTY 입력 앱, 포커스 탐색, ESP32 SPI 규약, 리눅스 연결 |
| [홈런처·제어센터·터미널](DESKTOP_APPS.md) | v15 개발분, 앱 등록 파일, 전원·시점 제어, 실제 셸 |
| [UI와 기본 앱 예제](UI_EXAMPLES.md) | v14 개발분, 큰 아이콘, 앱 입력, 실행·검증 방법 |
| [S/B 색과 이동·크기 조절](SOLID_RESIZE.md) | 현재 화면 동작, 타일 데이터 공유, 실보드 측정과 남은 문제 |
| [앱 연동](BOAYO.md) | 소켓 연결, 공유 화면 버퍼, 변경 영역 전송, 색 설정, 완료 확인 |
| [포인터와 실시간 화면](INPUT.md) | 버튼 배치, 포인터 닷 설정, PC 입력 연결, 상태 확인 |
| [웹에서 시점 조절](WEB_VIEW.ko.md) | HDMI 드래그·각도 조절·정면 복귀, 키 입력과 콘솔 전환 |

## 현재 동작

창의 스플래시 색 S와 실제 배경색 B를 따로 지정한다. 두 색 모두 RGB332의 0–255번 색을 사용할 수 있다.

- **처음 실행할 때:** 창 영역을 S색으로 먼저 표시하고, 콘텐츠 준비가 끝나면 B색 배경과 콘텐츠를 표시한다.
- **이동할 때:** 원래 창과 콘텐츠는 그대로 두고, S색 삼각형 타일 하나만 움직인다.
- **크기를 조절할 때:** 원래 창과 콘텐츠·버튼을 숨기고, S색으로 채운 빈 영역 전체를 늘리거나 줄인다. 윤곽선은 그리지 않는다.
- **마우스를 놓을 때:** 최종 위치·크기의 B색 창과 최신 콘텐츠를 한 번에 표시한다. 그동안 밀린 중간 상태는 차례로 그리지 않는다.
- **취소할 때:** 원래 창을 복원한다. 위쪽 창에 의한 가림과 아래쪽 창의 복원도 유지한다.

미리보기의 모든 타일은 각 장면 뱅크에 준비한 **같은 1 KiB짜리 S색 타일 데이터**를 참조한다. 드래그 중에는 픽셀을 다시 칠하지 않고 타일별 참조 정보를 바꾼다. 포인터 닷은 별도로 켜거나 끌 수 있으며, 꺼도 좌표 추적과 창 조작은 계속된다.

창에는 둥근 모서리나 고정 테두리가 없다. 콘텐츠보다 조금 넓은 영역을 배경 타일로 확보하고, 실제 삼각형 타일의 경계를 창 모양으로 사용한다. 타일 배치와 출력 방향에 따라 외곽 모양은 달라진다.

## 현재 구현

보아요는 앱의 소켓·공유 화면 버퍼 호출 방식을 유지하면서 창 관리와 입력 처리를 맡는다. 보시오는 투영과 출력 작업을 수행한다. 이전 WM의 합성기·장식·앱 실행 관리자를 그대로 띄우는 구조는 아니다.

- CPU 기하 계산은 Q24 고정소수점으로 처리한다. 창 각도는 0.25도 단위로 맞춘다.
- 앱과 WM은 기본적으로 BWM1 바이너리 메시지를 주고받는다. JSON은 진단·비교 경로로 남아 있다.
- 빠른 포인터 입력은 PTR1을 사용한다. 밀린 좌표는 최신 값으로 바꾸되 누름·놓기 순서는 보존한다.
- 앱의 변경 영역은 창마다 누적하고, 다음 갱신에서 최신 픽셀을 읽어 필요한 타일만 다시 투영한다.
- 두 투영 코어는 서로 다른 목적지 타일을 처리한다. 바뀌지 않은 타일은 재사용하거나 DMA로 복사한다.
- 기본 화면 게시 경로는 개선한 `BO_PUBLISH_COPY`다. 메타데이터 전체를 복사하고 출력 코어의 완료 응답을 기다린다.
- 장면은 두 뱅크를 번갈아 표시한다. 현재 표시 중인 뱅크의 픽셀을 덮어쓰지 않는다.

타일 목록 계산, 메타데이터 전송, 출력 완료 대기는 여전히 필요하다. 독립된 하드웨어 커서나 비동기 명령 처리기를 추가한 것은 아니다.

## 현재 검증 범위

v24는 같은 가운데 시점 `(37.75°, 2.75°)`에서 앞 창이 달라지는 것을 확인했다. 왼쪽 노출 부분을 보면 창 순서는 `[홈, 오른쪽, 왼쪽]`, 오른쪽을 보면 `[홈, 왼쪽, 오른쪽]`이 됐다. 창 위치·크기는 유지됐다. 실제 웹 키 입력 12회, 같은 창의 선택 유지, 빈 배경의 순서 유지도 확인했다. [실보드 결과](results/gaze-raise-board.json)와 [21.3초 동작 영상](evidence/gaze-raise-20261129/boayo-focus-raise-real-board.mp4)을 참고한다. 아래 v23 이하 기록은 이전 버전이다.

v23은 실제 COM4 웹 중계로 방향키·Enter 13개를 보내 두 설정창의 색 변경을 확인했다. `−25°`의 창 2는 S=3/B=255, `+25°`의 창 3은 S=164/B=73으로 각각 적용됐다. 같은 창에서 시선을 조금 바꿔도 선택 항목을 유지했고, 빈 배경과 창 겹침·숨김도 확인했다. 창 순서와 최종 기하 정보는 그대로였다. 키 수락 응답의 중앙값 282.37ms는 WM 수락까지이며 앱 화면 갱신 완료 시간이 아니다. [검사 범위와 지연 구간](GAZE_FOCUS.ko.md#실보드-검사)을 참고한다.

v17 홈은 프로세스 PID 96·창 ID 1을 유지했다. 실제 UART Home 6회와 별도의 홈 앱 중복 실행 뒤에도 하나씩만 남았다. 출력 시점 `(12°, 6°)`, `(-14°, -6°)`, `(0°, 0°)`에서 Home을 누르면 같은 홈이 중앙으로 왔다. UART 전송 완료부터 캡처의 중앙 홈을 3프레임 확인하기까지 1.68–1.87초였다. 시점마다 1회 관측이며 USB 캡처·폴링·확인 시간을 포함한다. 실제 캡처 색은 PC 미리보기와 차이가 있고 보드 날짜는 초기값으로 표시됐다. 이번 검사에서 색 보정·시계 동기화는 수행하지 않았다. [실보드 기록](results/design-board.json)을 참고한다.

v16c에서 UART Home·방향키·Enter, 홈 창의 외부 버튼 숨김, 일반 앱의 버튼, 실제 PTY 셸 명령을 실보드와 HDMI 캡처로 확인했다. 터미널에서 홈으로 복귀하는 시간은 UART 전송 완료부터 캡처의 홈 제목이 기준 화면과 일치하기까지 **1.31초**였다. 1회 관측이며 캡처 버퍼 지연을 포함한다. 일반 문자 타이핑은 기존 앱 입력 API로 가능하지만, 현재 `boayo-input`과 콘솔·HDMI 중계의 입력 버튼은 여섯 탐색 키만 전달한다.

| 기록 | 범위 |
|---|---|
| [home-caption-board.json](results/home-caption-board.json) | v16c 홈 창 버튼 숨김, 실제 PTY 셸, HDMI |
| [home-launcher-board.json](results/home-launcher-board.json) | v16b Home의 홈런처 재사용 |
| [keyboard-board.json](results/keyboard-board.json) | v16a 키 탐색과 느린 설정 갱신, 남은 문제 |
| [keyboard-validation.json](results/keyboard-validation.json) | 현재 소스·실행 파일 해시와 PC 검사 |
| [keyboard-image.json](results/keyboard-image.json) | v16c SD 이미지 구성·해시 |
| [keyboard-boot.json](results/keyboard-boot.json) | 실제 RV32 바이너리와 커널의 QEMU 부팅 검사 |

새 SD 이미지 자체를 보드에서 다시 부팅한 것은 아니다. 보드는 새 커널로 부팅한 뒤 WM 실행 파일을 v16c로 교체해 검사했다. 범용 UART·SPI·I²C 장치 등록은 확인했으며, 외부 장치와의 통신은 아직 검사하지 않았다. QEMU·모의 장치 검사는 실물 통신이나 화면 지연을 대신하지 않는다.

## v13 실보드 성능 기록

2026-11-25에 실제 보드에서 동작을 검사하고 부팅 파일을 저장했다. 아래 시간은 **PC의 마지막 드래그 입력부터 해당 목표가 실제 USB HDMI 캡처에 나타날 때까지**다.

| 동작 | 중앙값 | 관측 범위 | 횟수 |
|---|---:|---:|---:|
| v13 이동: S색 타일 하나 | 239.6 ms | 215.7–277.8 ms | 3 |
| v12 크기 조절: 외곽 타일 | 497.3 ms | 465.9–513.0 ms | 3 |
| v13 크기 조절: S색 전체 영역 | 529.5 ms | 458.3–674.3 ms | 3 |

10 Hz로 좌표 20개를 보내고, 마지막에는 앞선 경로와 구분되는 목표를 주었다. 크기 조절 두 버전은 같은 20×14도 창, 최종 기하 정보, 캡처 판정 영역으로 비교했다. 시간에는 HTTP·UART·USB 캡처 지연과 프레임 샘플링이 포함되며, 모니터의 광학 지연은 포함되지 않는다.

**이번 변경에서 크기 조절의 속도 개선은 확인되지 않았다.** 3회 측정만으로 작은 차이나 최악 지연을 단정할 수도 없다. 놓은 뒤 본창 완성까지는 별도의 보드 내부 소켓 검사에서 1.52초, 더 큰 확대 동작 검사에서 1.82초가 걸렸다. 각각 한 번 측정한 값이며, 1초 목표는 아직 달성하지 못했다.

| 검증 기록 | 파일 |
|---|---|
| 실보드 측정과 최종 상태 | [solid-resize-board.json](results/solid-resize-board.json) |
| 소프트웨어 검증 항목과 실행 파일 해시 | [solid-resize-validation.json](results/solid-resize-validation.json) |
| SD 이미지 구성과 해시 | [solid-resize-image.json](results/solid-resize-image.json) |
| 실제 RV32 실행 파일의 이미지 부팅 검사 | [solid-resize-boot.json](results/solid-resize-boot.json) |

에뮬레이터에서 얻은 시간은 실보드 성능으로 사용하지 않는다. 측정 구간과 입력 경로별 차이는 [S/B 미리보기 문서](SOLID_RESIZE.md)에 정리했다.

<a id="build-current"></a>
<a id="build-validate-and-package-the-current-release"></a>

## 빌드·검증·SD 이미지 제작

저장소 루트에서 WSL/Linux로 실행한다.

현재 소스는 v24다. 커널은 기존 Linux **6.12.0**, 도구 모음은 Buildroot **2025.02.19**의 RV32 GCC **13.4.0**을 유지한다. 소프트웨어 빌드와 검사는 다음과 같다. 이 명령은 SD 이미지를 만들거나 보드에 배포하지 않는다. 결과 수집에는 `validation/native.log`가 필요하다.

```sh
mkdir -p /var/tmp/triangle-gaze-raise-v24/validation
bash updates/triangle-wm/tools/validate_keyboard.sh /var/tmp/triangle-gaze-raise-v24/host
bash updates/triangle-wm/tools/build_fixed.sh /var/tmp/triangle-gaze-raise-v24/userland
python3 updates/triangle-wm/tools/collect_design.py --build /var/tmp/triangle-gaze-raise-v24 --output /mnt/d/temp/boayo-gaze-raise-v24
```

아래는 기존 v16c SD 이미지를 재현할 때의 절차다. 당시 소스는 커밋 `32c6036`에 있다. 기존 이미지·실보드 검증 기록과 현재 소스를 섞지 않는다.

```sh
bash updates/triangle-wm/tools/build_fixed.sh /var/tmp/triangle-keyboard-v16/userland
bash updates/triangle-wm/tools/build_keyboard_kernel.sh
bash updates/triangle-wm/tools/validate_keyboard.sh > /var/tmp/triangle-keyboard-native-tests.log
bash updates/triangle-wm/tools/package_keyboard.sh
python3 updates/triangle-wm/tools/test_keyboard_image.py
python3 updates/triangle-wm/tools/collect_keyboard.py --output /mnt/d/temp/haebancheon-keyboard-v16c
```

검증된 도구 모음은 `/var/tmp/haebancheon-userland-validation/buildroot/host/bin/`에 있다. 호스트 C++ 컴파일러·Python·`dtc`·`debugfs`·`e2fsck`·RV32 QEMU와 `/var/tmp/triangle-publish-copy/`의 기준 rootfs·커널·부팅 파일이 필요하다. 새 PC의 기반 환경 준비는 [재현 가능한 사용자 환경 빌드](../../software/userland/README.md)를 따른다. [키 입력 문서](KEYBOARD.ko.md#빌드와-검사)에 실행 순서와 검증 범위를 정리했다.

## 보드 실행과 실시간 화면

현재 SD 이미지의 `/etc/init.d/S99triangle-fixed`는 `/dev/bosio0`가 있으면 WM과 홈런처를 시작한다. 실행 파일은 먼저 `/run/triangle-wm-runtime/`으로 복사해 RAM에서 실행한다. `boayo-input`은 필요한 TTY에서 수동 실행한다.

| 항목 | 경로 |
|---|---|
| 설치된 WM | `/usr/bin/triangle-boayo-fixed` |
| 실행 중인 WM·앱·입력 클라이언트 | `/run/triangle-wm-runtime/` |
| WM PID | `/run/triangle-wm.pid` |
| 앱 PID | `/run/triangle-app.pid` |
| WM·앱 로그 | `/tmp/triangle-wm.log`, `/tmp/triangle-app.log` |

보드의 시작·종료 명령은 다음과 같다. 이미 실행 중일 때 `start`를 다시 호출해도 WM을 중복 실행하지 않는다.

```sh
triangle-fixed-start start
triangle-fixed-start stop
```

현재 콘솔·키 입력·실제 HDMI 중계는 [키 입력 문서](KEYBOARD.ko.md#live-monitor)의 `board_monitor.py`를 실행하고 `http://127.0.0.1:8770/`에서 본다. UART는 COM4, 115200 baud이며 DTR/RTS는 끈다. UART를 사용하는 PC 프로세스는 하나만 실행한다. 기존 포인터·앱 문자 입력 중계는 [INPUT.md](INPUT.md)를 참고한다.

검사한 v16c SD 이미지의 로컬 경로는 `D:\temp\haebancheon-keyboard-v16c\HAEBANCHEON-keyboard-v16.img`다. SD 이미지·실행 파일·장시간 녹화·장치별 원본 로그는 로컬 검증 산출물로 보관한다. 저장소에는 소스, 재현 절차, 이미지 구성·해시, 측정 요약과 문서용 대표 캡처·짧은 동작 영상만 포함한다. `evidence/`의 원본 자료는 기본적으로 Git에서 제외하고, 문서에서 직접 참조하는 대표 파일만 명시적으로 추가한다.

## 이전 버전 기록

현재 구현은 `feat/reproducible-linux-userland`의 `5f6ff539fae3e529ef53c1d90952dbe72ba609ea`를 바탕으로 `feat/triangle-tile-wm` 브랜치에서 개발했다.

초기의 6단계 실험, 외곽 타일·얇은 셀 윤곽 비교, 고정소수점·통신 방식의 분리 비교 등은 과거 기록으로 남겨 두었다. 당시 동작·경로·측정값을 현재 v16c의 결과로 읽지 않도록 주의한다. 이 문서의 [영문 원문](README_EN.md#earlier-experiments-and-foundations)에서 과거 문서 목록과 독립 실행형 `triangle-wm` 실험 절차를 확인할 수 있다.
