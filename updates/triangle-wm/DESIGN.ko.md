# 보아요 v17: 큰 아이콘과 한글 UI

v17 당시 적용한 디자인과 홈 동작 기록이다. 최신 디자인과 SD 이미지는 [v19 차분한 서재](LIBRARY.ko.md)를 참고한다. v17은 PC 검사·RV32 빌드·최종 SD 이미지의 에뮬레이터 부팅 검사에 이어, 2026-11-28 사용자가 새 SD로 부팅한 보드에서 홈을 확인했다. FPGA는 변경하지 않았다. 이미지 제작 단계의 검사와 실보드 기록을 구분한다.

## 화면

홈은 일반 앱의 28°×20°보다 조금 작은 26°×18°다. 배경 여유는 2°이며 일반 앱은 3°다. 콘텐츠 버퍼는 모두 360×240을 유지한다. 실제 창 외곽은 기존 삼각형 타일 배치가 결정한다.

홈에는 큰 보아요 이름과 날짜·시간, 3열 앱 아이콘을 배치한다. 아이콘 받침은 64픽셀, 내부 도형은 48픽셀이다. 앱 이름은 한글로 표시한다. 앱이 여섯 개를 넘으면 페이지 이동만 추가한다. 설명글과 수동 새로고침 버튼은 없다. 날짜·시간은 리눅스 시스템 시간을 한국 표준시로 표시한다. 다른 앱에는 보아요 이름·날짜·시간을 넣지 않는다.

제어센터는 84픽셀 아이콘을 가진 ‘정면으로’와 ‘전원 끄기’ 두 버튼을 가로로 배치한다. 정면 복귀는 출력 시점 0°·0°이며 홈을 현재 시선으로 부르는 동작과 별개다. 전원 종료는 기존 두 번 확인 정책을 유지한다. 메모·설정·대시보드도 같은 밝은 배경과 한글 UI를 사용한다. 포커스는 큰 사각 테두리 대신 선택 대상 아래 짧은 표시로 구분한다.

S색 스플래시 → B색과 첫 콘텐츠 동시 공개, S색 한 타일 이동, S색으로 채운 크기 조절, 변경 영역의 최신 내용 갱신은 기존 경로를 유지한다. 새 앱 기본 S는 RGB332 218, B는 255다. 터미널은 기존 어두운 배경을 유지한다.

## 홈 하나 유지하기

홈 앱은 WM 소켓 경로에 붙인 `.home.lock`을 실행 내내 잠근다. 중복 실행은 새 창을 만들지 않고 기존 WM에 Home 요청을 보낸 뒤 종료한다. 잠금 파일이 남아 있어도 프로세스가 종료되면 운영체제가 잠금을 해제한다. 실행한 다른 앱에는 잠금을 물려주지 않는다.

WM도 홈 창의 중복 등록을 거부한다. 등록 뒤에는 일반 창을 홈으로 바꾸거나 홈의 식별 이름을 바꿀 수 없다. 프로세스 잠금과 창 등록 검사를 함께 적용한다.

Home을 누르면 현재 yaw·pitch를 목표로 저장한다. 홈이 있으면 같은 창 ID의 위치를 바꾸고 맨 앞으로 올린다. 없으면 홈 프로세스를 실행하고 저장한 좌표로 창을 만든다. 출력 시점 자체는 바꾸지 않는다. 기존 화면 버퍼와 앱 상태를 재사용하며 위치가 바뀐 경우에만 투영 계획을 무효화한다.

## 앱 목록 자동 갱신

`/etc/boayo/apps.json`을 단조 시계 기준 10초마다 다시 읽는다. 앱 이름·실행 명령·아이콘·색이 같으면 콘텐츠 갱신을 요청하지 않는다. 분이 바뀌었을 때만 시계의 변경 영역을 보낸다. 자동 갱신으로 실행 중인 앱이나 홈 프로세스를 재시작하지 않는다. 페이지와 유효한 포커스 ID도 유지한다.

설정 파일이 잘못되면 이전 목록을 유지하고 오류를 로그에 남긴다. 이름은 유효한 UTF-8, 최대 56바이트이며 실제 그리기 폭이 96픽셀 이하여야 한다. 목록은 최대 24개다. 명령 인자는 기존처럼 배열로 전달하며 셸 문자열로 변환하지 않는다.

## 한글 글꼴

Noto Sans KR에서 16픽셀·500 굵기의 1비트 비트맵을 미리 생성해 실행 파일의 읽기 전용 데이터에 넣었다. 현대 한글 11,172자, 호환 자모 94자, ASCII 95자를 포함한다. 비트맵은 363,552바이트다. 런타임 글꼴 엔진·실수 연산·외부 글꼴 파일 로딩은 필요 없다. 큰 제목은 정수 2배로 그린다. 가로로 이어진 글자 픽셀은 묶어서 채운다.

원본은 [Google Fonts의 Noto Sans KR](https://github.com/google/fonts/tree/main/ofl/notosanskr)이다. [라이선스](assets/NotoSansKR-OFL.txt)와 [원본·생성물 해시](src/ui_font_generated.json)를 함께 보관한다. 생성 도구는 `tools/generate_ui_font.py`이며 Pillow 12.0.0을 사용했다. 같은 원본 글꼴과 버전으로 생성한다.

```powershell
python updates/triangle-wm/tools/generate_ui_font.py <원본 글꼴.ttf> updates/triangle-wm/src/ui_font_generated.hpp
```

이번 범위는 UI의 한글 표시다. 편집기 문서와 터미널 화면은 기존 ASCII 경로를 유지한다. 한글 입력기, UTF-8 문서 편집, 터미널의 한글 셀 처리는 아직 추가하지 않았다.

## 검사

`tools/validate_keyboard.sh /var/tmp/triangle-design-v17/host`로 실제 WM·앱 소켓, TTY·SPI 모의 입력, 한글 글꼴, 자동 갱신, 기존 편집·PTY 경로를 검사한다. `tests/check_ui_design.cpp`는 10초 경계를 넘겨 목록 갱신과 잘못된 목록의 복구를 검사한다. Home 검사는 처음 생성과 재호출의 서로 다른 시점, 같은 창 ID 재사용, 중복 프로세스 종료, 중복 창 거부, 출력 시점 유지와 작은 창 크기를 확인한다.

RV32 실행 파일은 `tools/build_fixed.sh /var/tmp/triangle-design-v17/userland`로 빌드한다. 새 기능은 `features.json`에 기록하고, 이미지 패키징 시 버전을 `fixed-wm-design-v17`로 구분한다. 기존 v16c 이미지와 실보드 측정값은 덮어쓰지 않는다.

검사를 통과한 실행 파일은 `tools/collect_design.py`로 `D:\temp\boayo-design-v17\bin`에 모은다. [검사 결과와 실행 파일 해시](results/design-v17.json)를 함께 보관한다.

## SD 이미지

구울 파일은 `D:\temp\boayo-design-v17\HAEBANCHEON-design-v17.img`다. 같은 폴더의 `SHA256SUMS.txt`에서 해시를 확인할 수 있다. 기존 v16c 이미지와 분리해 보관한다.

기존 Linux 6.12.0-haebancheon-keyboard 커널·장치 트리·부팅 파일에 v17 실행 파일과 한글 앱 목록·글꼴 라이선스를 넣었다. 개선된 게시 드라이버, TTY·SPI·I²C 연결도 유지한다. 새 FPGA 비트스트림이나 GPIO 변경은 포함하지 않는다.

최종 이미지에서 실제 RV32 커널과 앱을 부팅했다. 한글 UI 등록 정보, 제어센터·설정의 픽셀 일치, TTY 키 입력, 홈의 중복 실행 방지·시선 중앙 이동·크기, RAM 실행 준비를 검사했다. QEMU는 보드의 출력 하드웨어를 재현하지 않으므로 HDMI 화면과 지연시간은 보드에서 확인해야 한다.

이미지 제작 명령은 README의 현재 빌드 절차 다음에 실행한다.

```sh
TRIANGLE_IMAGE_PLATFORM=/var/tmp/triangle-keyboard-v16 python3 updates/triangle-wm/tools/package_fixed.py --build /var/tmp/triangle-design-v17/userland --output /var/tmp/triangle-design-v17/release --name HAEBANCHEON-design-v17.img
python3 updates/triangle-wm/tools/test_keyboard_image.py --image /var/tmp/triangle-design-v17/release/HAEBANCHEON-design-v17.img --output /var/tmp/triangle-design-v17/qemu --reference-app /var/tmp/triangle-design-v17/host/triangle-examples-host
python3 updates/triangle-wm/tools/collect_design.py --image /var/tmp/triangle-design-v17/release/HAEBANCHEON-design-v17.img
```

SD에 구운 뒤 부팅하면 홈런처가 시작된다. UART 콘솔에서 `boayo-input`을 실행하면 Home·방향키·Enter를 전달할 수 있다. Ctrl+C를 누르면 콘솔로 돌아온다. 한글 UI 표시를 지원하며 편집기·터미널의 한글 입력은 아직 지원하지 않는다.

## 2026-11-28 실보드 홈 검사

실제 COM4 UART와 USB HDMI 캡처를 사용했다. Home 6회 반복과 홈 앱의 별도 중복 실행 뒤에도 **PID 96·창 ID 1** 하나씩을 유지했다. 홈 크기는 26°×18°였고 외부 창 버튼도 없었다.

| 호출 전 출력 시점 | 호출 후 홈 좌표 | 중앙 홈 캡처 확인 |
|---|---|---|
| 12°, 6° | 12°, 6° | 1.747초 |
| -14°, -6° | -14°, -6° | 1.681초 |
| 0°, 0° | 0°, 0° | 1.867초 |

시점마다 1회씩 관측했다. 시간은 실제 UART 전송 완료부터 중앙 홈의 콘텐츠 영역이 기준 영상과 일치하는 새 캡처 3개를 확인할 때까지다. USB 캡처 버퍼·폴링·3프레임 확인을 포함하며 광학 지연이나 순수 WM 처리 시간은 아니다. 첫 시점은 앱 소켓의 출력 시점 정보도 읽어 12°·6°가 유지됨을 확인했다. 나머지는 홈의 월드 좌표와 중앙 HDMI 기준 영상의 일치를 함께 사용했다.

별도 진단에 사용한 보드 Python의 표준 JSON 모듈 초기화가 오래 걸려 중지했다. 가벼운 원시 소켓 조회로 첫 시점 정보를 받았으며, 진단 실행 시간은 위 입력 반응 시간에 넣지 않았다.

검사 후 정면 0°·0°에 홈을 두고 TTY 키 입력과 실시간 콘솔·HDMI 중계를 켜 뒀다. [실보드 결과](results/design-board.json)에 원본 수치와 범위를 기록했다. 실제 캡처의 색상은 PC RGB 미리보기와 차이가 있고 날짜는 1월 1일로 표시됐다. 색 보정과 시계 자동 동기화는 이번 홈 검사에서 수행하지 않았다.
