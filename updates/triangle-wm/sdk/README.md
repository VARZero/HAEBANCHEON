# 보아요 앱 SDK 사용 설명서

SDK 1.0 / C ABI 1. 해반천의 보아요 WM에서 실행하는 앱을 **보드에 내장된 GCC·G++·Python 3**로 만든다. 별도 패키지를 내려받을 필요는 없다. 기본 앱을 고치거나 WM에 앱 코드를 넣을 필요도 없다.

앱은 별도 프로세스로 실행된다. 앱이 그린 RGB332 화면과 입력 영역을 보아요에 보내면, 보아요가 창 관리·시선 포커스·타일 합성을 맡는다. Python도 같은 C 라이브러리를 호출하므로 한글 그리기와 변경 픽셀 탐색은 공통 경로를 쓴다.

## 목차

1. [설치와 확인](#설치와-확인)
2. [첫 앱 실행](#첫-앱-실행)
3. [Python으로 창 만들기](#python으로-창-만들기)
4. [C와 C++에서 사용하기](#c와-c에서-사용하기)
5. [색·글자·입력](#색글자입력)
6. [부분 갱신과 완료 확인](#부분-갱신과-완료-확인)
7. [창 위치와 크기](#창-위치와-크기)
8. [홈에 앱 등록하기](#홈에-앱-등록하기)
9. [API와 오류 대처](#api와-오류-대처)
10. [개발 PC에서 빌드·검사](#개발-pc에서-빌드검사)

## 설치와 확인

SDK를 포함한 SD 이미지에서는 바로 사용할 수 있다. 기존 이미지에는 RV32용 `boayo-sdk.tar.gz`를 풀어 설치한다. PC용 라이브러리를 보드에 설치하면 안 된다.

```sh
mkdir -p /tmp/boayo-sdk
gzip -dc /tmp/boayo-sdk.tar.gz | tar -xf - -C /tmp/boayo-sdk
python3 /tmp/boayo-sdk/install.py
boayo-sdk info
python3 -c 'import boayo; print(boayo.__version__)'
gcc --version
g++ --version
```

설치는 WM을 재시작하지 않는다. 기존 앱도 계속 실행된다. 라이브러리 교체 후 이미 실행 중이던 SDK 앱은 종료했다 다시 실행해야 새 라이브러리를 쓴다. 설치 파일은 체크섬을 확인한 뒤 복사한다. 전원 차단을 동반하는 전체 설치 트랜잭션을 보장하지는 않는다.

보드로 전송한 압축 파일의 SHA-256을 **이미 확인한 경우에만** `python3 /tmp/boayo-sdk/install.py --verified-transfer`로 개별 파일의 중복 검사를 생략할 수 있다. 기본 설치는 각 파일을 다시 확인한다. 느린 CPU에서 큰 글꼴 소스까지 검사하면 설치가 오래 걸릴 수 있다. SDK가 포함된 SD로 부팅할 때는 이 설치 과정이 필요 없다.

| 파일 | 설치 위치 |
|---|---|
| C 헤더 | `/usr/include/boayo.h` |
| C++ 헤더 | `/usr/include/boayo.hpp` |
| 공통 라이브러리 | `/usr/lib/libboayo.so.1.0.0` 및 `.so.1`, `.so` 링크 |
| Python 모듈 | 실행 중인 Python의 `site-packages/boayo/` |
| 앱 생성·등록 도구 | `/usr/bin/boayo-sdk` |
| 이 설명서 | `/usr/share/boayo-sdk/README.md` |
| 실행 예제 | `/usr/share/boayo-sdk/examples/` |
| 라이브러리 소스 | `/usr/share/boayo-sdk/source/` |
| 글꼴 이용 조건 | `/usr/share/boayo-sdk/NotoSansKR-OFL.txt` |

보아요 WM은 별도로 실행 중이어야 한다. 기본 소켓은 `/tmp/bosio-wm.sock`이다. 앱과 WM은 같은 사용자 권한으로 실행한다. 다른 소켓에 연결할 때는 `BOAYO_SOCKET` 환경변수 또는 창 생성 옵션 `socket_path`를 쓴다.

## 첫 앱 실행

작업 파일은 재부팅 후에도 남는 `/data` 아래에 두는 것을 권한다. `/tmp`는 재부팅하면 사라진다.

```sh
mkdir -p /data/src
cd /data/src

boayo-sdk new my-python --language python
python3 my-python/main.py

boayo-sdk new my-c --language c
cd my-c
make
./app
```

`new`는 카운터 예제를 복사한다. 같은 이름의 폴더가 있으면 덮어쓰지 않는다. `--language cpp`는 C++ 예제를 만든다. 세 예제 모두 더하기·초기화 버튼을 제공하며 방향키·Enter 또는 포인터로 조작할 수 있다. 닫기 버튼으로 종료한다.

예제를 그대로 빌드하려면 다음과 같이 한다.

```sh
mkdir -p /data/boayo-examples
cp /usr/share/boayo-sdk/examples/* /data/boayo-examples/
cd /data/boayo-examples
make
./counter-c
# C++: ./counter-cpp
# Python: python3 counter.py
```

## Python으로 창 만들기

```python
from boayo import Window

with Window("내 앱", background=255, splash=41) as window:
    canvas = window.canvas
    canvas.clear(255)
    canvas.text(24, 24, "안녕하세요", scale=2, paper=255)
    canvas.button("confirm", 24, 164, 312, 48, "확인")

    def on_event(event):
        if event.kind == "click" and event.target == "confirm":
            canvas.rect(24, 84, 312, 40, 255)
            canvas.text(24, 88, "확인했습니다", paper=255)

    window.run(on_event)
```

창의 기본 원본 크기는 **360×240픽셀**이다. 좌표는 원본 화면의 왼쪽 위가 `(0, 0)`이며 오른쪽이 +x, 아래쪽이 +y다. HDMI 화면 좌표나 삼각 타일 번호를 직접 계산하지 않는다.

창 생성 때 앱이 지정한 **스플래시 색 S**가 먼저 표시된다. 앱이 첫 화면을 준비해 `present()`하면 **배경색 B와 콘텐츠**가 함께 표시된다. `Window.run()`은 첫 화면을 표시하고 이벤트 처리를 시작한다. 이후에는 처리한 이벤트 묶음마다 `present(wait=False)`를 호출한다. 변경이 없으면 제출하지 않는다.

S/B 색은 앱 설정이다. `background`는 콘텐츠 바깥의 창 배경이고, `canvas.clear()`는 앱의 원본 화면을 칠한다. 두 색을 맞추려면 둘 다 같은 값을 지정한다. 창을 움직일 때는 S색 타일 하나, 크기를 조절할 때는 S색으로 채운 영역을 보아요가 표시한다. 앱이 미리보기를 다시 그리지 않는다.

오래 걸리는 초기 작업은 **창을 만든 뒤** 수행하면 먼저 S색이 보인다. 계산과 파일 읽기를 끝낸 뒤 첫 콘텐츠를 게시한다.

## C와 C++에서 사용하기

C는 헤더 하나와 라이브러리 하나만 연결한다. SDK 내부의 JSON·소켓·글꼴 헤더를 앱에 포함하지 않는다.

```c
#include <boayo.h>
#include <stdio.h>

int main(void) {
    boayo_options options;
    boayo_options_init(&options);
    options.title = "C 앱";
    options.background = 255;
    options.splash = 41;
    boayo_window *window = boayo_window_open(&options);
    if (!window) { fprintf(stderr, "%s\n", boayo_last_error()); return 1; }
    boayo_canvas *canvas = boayo_window_canvas(window);
    if (boayo_canvas_clear(canvas, 255) < 0 ||
        boayo_canvas_text(canvas, 24, 24, "안녕하세요", 37, 2, 255) < 0 ||
        boayo_window_present(window, 1, NULL) < 0) {
        fprintf(stderr, "%s\n", boayo_last_error());
        boayo_window_close(window); return 1;
    }
    int running = 1;
    while (running) {
        boayo_event events[32];
        int count = boayo_window_events(window, 1000, events, 32);
        if (count < 0) { fprintf(stderr, "%s\n", boayo_last_error()); break; }
        for (int i = 0; i < count; ++i)
            if (events[i].kind == BOAYO_EVENT_CLOSED) running = 0;
    }
    boayo_window_close(window);
    return 0;
}
```

```sh
gcc -O2 -Wall -Wextra main.c -lboayo -o my-app
./my-app
```

C++는 `boayo.hpp`의 `boayo::Window`, `boayo::Canvas`를 쓴다. 창은 범위를 벗어나면 자동으로 닫히며, 실패 시 `std::runtime_error`가 발생한다. 완성된 예제는 `counter.cpp`에 있다.

```sh
g++ -std=c++17 -O2 -Wall -Wextra main.cpp -lboayo -o my-app
```

C 앱도 공통 라이브러리 내부에서는 C++ 런타임을 사용한다. SDK가 포함된 이미지에는 해당 런타임이 설치돼 있다. `gcc` 명령에 직접 `-lstdc++`를 추가할 필요는 없다.

기존 이미지의 GCC 13.4는 C++ 헤더 경로를 `usr/include/...`라는 상대 경로로 기록해 작업 폴더에 따라 `<stdexcept>` 등을 찾지 못했다. SDK 설치와 새 이미지 제작 때 `g++`·`c++` 진입점에 절대 헤더 경로를 추가한다. 실제 `riscv32-buildroot-linux-musl-g++` 바이너리는 그대로 둔다. 일반 앱은 `g++` 명령을 사용한다.

## 색·글자·입력

### 색과 글꼴

색은 출력 팔레트의 **0..255번 인덱스**다. RGB332 형식이지만 회색 보정이 포함되므로, RGB888에서 색을 고를 때는 `boayo.color(r, g, b)` / `boayo_color(r,g,b)`를 쓴다. 별도의 비트 조합으로 색을 추측하지 않는다.

| 용도 예시 | 인덱스 |
|---|---|
| 밝은 배경 | 255 |
| 본문 글자 | 37 |
| 회색 버튼 바탕 | 219 |
| 따뜻한 메모 바탕 | 250 |
| 강조 | 46 |
| 저장됨 / 저장 안 됨 | 45 / 168 |
| 기본 예제 스플래시 | 41 |

`canvas.text()`는 UTF-8 문자열과 내장 한글 글꼴을 사용한다. 기본 16픽셀, `scale=2`는 32픽셀이다. 한글 완성형·호환 자모·ASCII를 포함하며, 준비되지 않은 문자는 대체 글리프로 표시한다. 모든 유니코드 문자를 지원하는 것은 아니다. 잘못된 UTF-8은 오류다. 글꼴 엔진이나 폰트 파일을 앱마다 읽지 않는다.

`paper`는 글자 가장자리의 바탕색이다. `256`은 마지막 `clear()` 색을 사용한다. 다른 색의 사각형 위에 글자를 쓸 때는 그 사각형 색을 지정한다. 글자는 주변을 지우지 않는다. 숫자가 `100`에서 `9`로 바뀔 수 있다면 먼저 고정된 숫자 영역을 `rect()`로 지운다.

한 줄의 글자 폭은 `boayo.text_width("문구", scale=1)` / `boayo_text_width()`로 구한다. 줄바꿈과 탭 없는 문자열을 받는다.

### 버튼과 포커스

```python
canvas.button("save", 24, 164, 144, 48, "저장", paper=219, ink=37)
canvas.target("body", 24, 64, 312, 84)  # 직접 그린 입력 영역
canvas.remove_target("body")
```

ID는 1..64바이트이며 `$`로 시작할 수 없다. 같은 ID를 다시 등록하면 기존 영역을 교체한다. 버튼을 다시 그릴 때마다 영역이 중복되지 않는다. 최대 128개다. 버튼은 최소 24×32픽셀이며 문구가 안에 들어가야 한다. 영역은 원본 화면 안에 있어야 한다.

`clear()`는 픽셀과 입력 영역을 모두 비운다. 전체 배치를 다시 그릴 때 쓴다. 일부만 갱신할 때는 `rect()`, `text()`, `button()`을 사용한다.

시선 중앙에 보이는 창을 보아요가 포커스하고 맨 앞으로 올린다. 방향키는 등록된 입력 영역 사이를 이동한다. Enter는 선택한 영역에 `click` 이벤트를 보낸다. Home은 앱 이벤트가 아니라 홈 호출이다. `$close`는 WM의 닫기 버튼이며 앱이 등록하지 않는다.

| Python `event.kind` | 의미 | 주요 필드 |
|---|---|---|
| `focus` | 입력 영역 선택 변경 | `target` (선택 해제 시 빈 문자열) |
| `click` | 포인터 또는 Enter로 활성화 | `target`, `x`, `y` |
| `text` | 텍스트 입력 | `text` |
| `key` | 앱용 키 입력 | `key`, `shift`, `ctrl` |
| `closed` | WM에서 창 닫음 | `window_id` |

포인터 클릭도 마지막 게시 때 등록한 영역과 비교해 `target`을 채운다. 대상이 없는 클릭의 `target`은 빈 문자열이다. 클릭 좌표는 앱 원본 화면 기준이다. 꺼진 영역(`enabled=False`)은 선택과 클릭 대상에서 제외한다. 포인터 표시 여부는 보아요 설정이며 앱이 임의로 켜지 않는다.

UART에서는 `boayo-input`을 실행하면 Home·방향키·Enter를 전달할 수 있다. 현재 TTY 탐색 모드는 한국어 입력기나 임의의 문자 입력기를 제공하지 않는다. 앱의 `text` 이벤트 지원과 실제 키보드·입력기의 문자 입력 범위는 구분한다. SPI 리모컨 입력 규약은 상위 문서 `KEYBOARD.ko.md`를 참고한다.

현재 WM의 `input_text`는 ASCII만 허용한다. **한글 표시와 한글 입력은 별개이며 한글 입력기는 아직 없다.**

## 부분 갱신과 완료 확인

그리기는 앱 메모리만 바꾼다. `present()`에서 그동안 그린 영역을 합치고, 이전 제출 내용과 비교해 **실제로 바뀐 픽셀 영역만** 공유 버퍼에 복사한다. 첫 제출은 전체 화면이다. 내용이 같으면 `changed=False`, `copied_bytes=0`이 된다. 버튼 선택 표시가 달라진 경우에는 그 작은 영역도 포함한다.

```python
canvas.rect(24, 82, 312, 56, 255)
canvas.text(24, 90, str(latest_count), scale=2, paper=255)
receipt = window.present()  # 기본 wait=False
print(receipt.generation, receipt.sequence, receipt.copied_bytes)
# 해당 제출 또는 그 이후 최신 화면의 출력 완료가 필요한 경우에만:
window.wait(receipt.generation)
```

| 호출 | 반환 시점 |
|---|---|
| `present(wait=False)` | WM이 변경 픽셀을 자신의 최신 상태로 복사하고 응답한 뒤 |
| `present(wait=True)` | 위 과정과 `wait_present` 완료 응답 뒤 |
| `wait(generation)` | 해당 세대 이상이 게시된 뒤 |

접수 후에는 공유 슬롯을 재사용해도 된다. 대기 중에 `10 → 11 → 12`를 제출하면 WM은 합친 변경 영역에 **최신 12**를 사용할 수 있다. 중간 세대가 각각 화면에 표시된다는 보장은 없다. `wait()`도 특정 중간 화면을 반드시 보여주게 하는 기능은 아니다.

`wait=False`도 완료 응답까지는 기다리는 호출이다. 현재 투영 작업이 진행 중이면 접수도 늦어질 수 있다. 별도 백그라운드 전송 스레드나 하드웨어 선점 기능은 없다. 60 FPS나 일정한 지연 시간을 보장하지 않는다. `copied_bytes`는 앱→WM으로 복사한 RGB332 바이트 수다. 합친 사각형 안의 바뀌지 않은 픽셀도 포함될 수 있으며, DMA 전송량이나 최종 HDMI 지연을 뜻하지 않는다.

앱 자체도 밀린 상태를 전부 그리지 말고 최신 상태를 한 번 그리는 편이 좋다. 이벤트는 순서를 유지해 처리하되 한 이벤트 묶음에서 숫자가 여러 번 변하면 마지막 숫자를 그린 후 한 번 제출한다. 입력 이벤트 자체를 버리는 기능과는 다르다.

직접 이벤트 루프를 만들 때 `window.events(timeout_ms=1000)`을 쓴다. `0`은 즉시 확인이다. C에서는 작은 배열을 넘겨도 남은 이벤트를 다음 호출에 전달한다. 한 번의 최대 반환은 128개다.

### 외부 픽셀 데이터

```python
# 팔레트 인덱스로 채운 16×16 이미지, 행 간격 16바이트
canvas.blit(20, 60, 16, 16, bytes([46]) * 256)
window.present()
```

`blit()`은 원본 화면 안에 들어오는 사각형과 연속 메모리를 받는다. C에서는 `boayo_canvas_pixels()`로 픽셀 배열에 직접 쓸 수도 있다. 이때 **반드시 `boayo_canvas_damage()`로 바뀐 범위를 알린다.** 배열은 `width×height`, 행 간격은 `width`바이트다. Python은 닫힌 창의 메모리를 실수로 참조하지 않도록 원시 포인터를 노출하지 않는다.

## 창 위치와 크기

**v26 WM이 위치와 활성화 정책을 관리한다.** SDK는 홈 좌표를 읽거나 홈을 숨기지 않는다. WM에서 실행한 구형 SDK 앱도 이 정책을 받는다. 실행 요청 때 저장한 좌표는 출발 창이 사라져도 유지한다.

홈에서 실행한 앱의 첫 창 기본 위치는 **홈 창의 중심**이다. 홈을 띄운 뒤 시선을 바꾸어도 앱은 홈이 있던 자리에 열린다. 콘솔에서 직접 실행한 앱이나 추가 창은 **생성 시점의 현재 시선 중앙**을 사용한다. `at_view_center=False`로 위치를 지정하면 홈과 시선에 관계없이 지정한 좌표를 사용한다.

위치·크기 각도는 모두 부호 있는 **0.25도 단위 정수 Q2**로 전달한다. 예를 들어 28도는 112, -12.25도는 -49다. 앱의 픽셀 크기와 화면에서 차지하는 각도 크기는 서로 다른 값이다.

```python
from boayo import Window, q2
with Window("고정 위치", at_view_center=False,
            yaw_q2=q2("12.25"), pitch_q2=q2(0),
            width_q2=q2(28), height_q2=q2(20)) as window:
    window.canvas.clear(255)
    window.present(wait=True)
    window.move(q2(20), q2(0), wait=True)
    window.resize(q2(32), q2(24), wait=True)
```

Python `q2()`는 정수 또는 정확한 0.25도 단위 문자열을 받는다. `q2(12.25)`처럼 float를 넘기면 오류다. C의 `BOAYO_DEG(28)`은 정수 도 단위를 Q2로 바꾼다. 소수 각도는 Q2 정수를 직접 쓴다. 앱 API와 그리기 계산은 정수 기반이며, Python·C++ 런타임 전체에서 부동소수점 자료형이 사라진다는 뜻은 아니다.

허용 범위: 방위각 ±180도, 고도각 ±80도, 각도 크기 1..100도, 바깥 배경 여백 0..10도. 극점 근처 등 조합에 따라 WM이 추가로 거부할 수 있다. `resize()`는 원본 해상도를 바꾸지 않는다. 원본 픽셀 수를 바꾸려면 새 창을 만든다.

`mapped(False)`로 숨기고 `mapped(True)`로 다시 표시한다. `raise_window()`와 `activate()`는 WM에 표시·앞으로 올리기·포커스를 요청한다. 첫 콘텐츠 준비 전이면 홈 전환은 예약만 한다. 이 API의 이동·크기 변경은 확정 좌표를 설정한다. 사용자의 드래그 미리보기는 WM이 처리하며 별도 앱 루프가 필요 없다.

### 다른 앱 실행과 창 활성화 요청

```python
# 현재 창이 첫 콘텐츠를 게시한 뒤 호출한다.
launch_id = window.launch("my-counter")
window.activate(wait=True)
```

`launch()`는 WM 목록의 앱 ID를 받고 실행 ID를 반환한다. 응답은 실행 접수이며 화면 완료가 아니다. 출발 창의 중심 저장·자식 프로세스 실행·창 기본 위치·첫 콘텐츠 후 홈 숨김은 WM이 처리한다. 앱이 직접 별도 프로세스를 실행하면 이 실행 문맥이 생기지 않는다.

| Python / C++ | C |
|---|---|
| `activate(wait=False)` | `boayo_window_activate(window, wait)` |
| `launch(app_id)` | `boayo_window_launch(origin, app_id, &launch_id)` |

새 함수는 v26 SDK 라이브러리와 WM이 필요하다. 기존 ABI 1 함수와 구조체는 유지한다. 새 WM의 기본 배치 정책을 받는 데는 구형 SDK 앱의 재빌드가 필요 없다. `setsid()`로 실행 그룹을 바꾸는 GUI 데몬은 자동 실행 문맥 추적 대상이 아니다. 상세 규칙은 [창 활성화 정책](../WINDOW_ACTIVATION.ko.md)을 참고한다.

## 홈에 앱 등록하기

```sh
boayo-sdk register --id my-counter --name 카운터 --color 219 \
  --command /data/src/my-c/app

boayo-sdk register --id py-counter --name 숫자 \
  --command /usr/bin/python3 /data/src/my-python/main.py

boayo-sdk list
boayo-sdk unregister --id my-counter
```

`--command`는 마지막 옵션으로 쓴다. 뒤의 항목은 모두 실행 인자다. 셸 문자열로 합치거나 `sh -c`로 실행하지 않는다. 실행 파일과 파일 인자는 절대 경로로 두는 편이 안전하다. 홈에서 실행할 때 작업 폴더를 앱 폴더로 바꿔주지 않는다.

기본 목록은 `/etc/boayo/apps.json`이며 최대 24개다. WM이 목록을 읽고 홈은 10초마다 WM에 갱신을 요청한다. 등록 시 기존 항목을 유지하고 같은 ID만 교체한다. 파일 잠금·임시 파일·동기화 후 이름 변경으로 저장한다. 잘못된 입력이면 기존 목록을 덮어쓰지 않는다. `--catalog PATH`는 등록 도구의 편집 대상만 바꾼다. 실제 실행 목록을 바꾸려면 WM 시작 환경의 `BOAYO_APPS`도 같은 경로로 설정한다.

아이콘을 지정하려면 JSON 파일에 **4자리 16진수 문자열 16행**을 넣고 `--icon icon.json`을 쓴다. 한 비트가 한 픽셀이며 상위 비트가 왼쪽이다. 홈에서는 이를 확대해 표시한다. 생략하면 기본 앱 아이콘을 쓴다. 앱 이름은 한글 6자 정도로 짧게 정한다.

## API와 오류 대처

| Python | C 함수 |
|---|---|
| `Window(...)`, `close()`, `id`, `canvas` | `boayo_options_init`, `boayo_window_open/close/id/canvas` |
| `present()`, `wait()`, `events()` | `boayo_window_present/wait/events` |
| `colors()`, `move()`, `resize()`, `mapped()`, `raise_window()` | `boayo_window_colors/move/resize/mapped/raise` |
| `Canvas(...)`, `close()` | `boayo_canvas_create/destroy` |
| `clear()`, `rect()`, `text()`, `button()` | `boayo_canvas_clear/rect/text/button` |
| `target()`, `remove_target()`, `blit()`, `save_ppm()` | `boayo_canvas_target/remove_target/blit/save_ppm` |
| `color()`, `q2()` | `boayo_color`, `BOAYO_DEG` |

정확한 C 인자와 구조체는 `boayo.h`에 있다. C 함수는 실패 시 `-1` 또는 `NULL`을 반환하고 `boayo_last_error()`에 오류를 남긴다. 다음 SDK 호출 전에 읽는다. `boayo_color()`는 유효한 0..255 채널만 전달한다. 버전은 `boayo_version()`, ABI는 `boayo_abi_version()`으로 확인한다. Python은 `boayo.Error` 또는 잘못된 인자의 `ValueError`를 발생시킨다. C++는 예외를 던진다.

창 하나가 자기 연결과 캔버스를 소유한다. 연결이 끊어지면 보아요가 해당 창을 정리한다. C에서 창의 캔버스는 빌려 쓰는 포인터다. `boayo_window_close()` 뒤에는 캔버스도 사용할 수 없다. 같은 핸들을 두 번 닫거나 닫은 포인터로 호출하면 안 된다. Python의 `close()`는 반복 호출해도 안전하며 닫힌 창·캔버스로 그리면 오류가 난다.

**하나의 창과 캔버스는 같은 스레드에서 사용한다.** 여러 스레드의 동시 호출, fork 후 기존 연결 재사용, 자동 재연결은 지원하지 않는다. 백그라운드 계산 결과는 큐 등에 넣어 UI 스레드에서 반영한다. `Window`를 모듈 전역에 영원히 보관하기보다 `with`로 범위를 정한다. WM이 창을 닫으면 `closed` 이벤트를 처리하고 앱을 종료한다.

| 증상 | 확인할 것 |
|---|---|
| `connect WM` 오류 | WM 실행 여부, 소켓 경로, 사용자 권한 |
| `libboayo.so.1`을 못 찾음 | SDK 설치 여부, RV32용 라이브러리인지 확인 |
| `import boayo` 실패 | 앱을 실행하는 Python과 SDK 설치에 쓴 Python이 같은지 확인 |
| `Exec format error` | PC용 바이너리를 보드에서 실행하지 않았는지 확인 |
| 글자에 이전 숫자가 남음 | 다시 쓰기 전에 글자 영역을 지웠는지 확인 |
| 버튼을 눌러도 반응 없음 | `events()` 처리, `target` 비교, `present()` 호출 여부 |
| 캔버스를 바꿨는데 변화 없음 | `present()` 호출 여부, 직접 픽셀 썼다면 `damage()` 여부 |
| S색만 보임 | 첫 콘텐츠 준비·제출 실패 여부, 앱 오류 로그 |
| 갱신이 늦음 | 접수 시간과 화면 완료 시간을 따로 측정; 원본 생성·전체 다시 그리기 확인 |
| 홈에 앱이 안 뜸 | 절대 실행 경로, 목록 제한, 10초 갱신 주기, 홈 앱 로그 |

## 개발 PC에서 빌드·검사

리눅스 또는 WSL에서 저장소 루트를 기준으로 실행한다.

```sh
# PC에서 검사할 라이브러리
bash updates/triangle-wm/sdk/build.sh /var/tmp/boayo-sdk-host

# 실제 보드용: 현재 재현 가능한 빌드 환경의 GCC 13.4, RV32 IMA / ILP32
CXX=/var/tmp/haebancheon-userland-validation/buildroot/host/bin/riscv32-buildroot-linux-musl-g++ \
  bash updates/triangle-wm/sdk/build.sh /var/tmp/boayo-sdk-rv32
```

패키지에는 라이브러리·헤더·Python·예제·설명서·소스·글꼴 라이선스와 SHA-256 목록이 들어간다. 일반 앱을 보드에서 빌드할 때는 크로스 컴파일러가 필요 없다. 라이브러리 자체를 보드에서 다시 만들려면 `/usr/share/boayo-sdk/source`를 작업 폴더로 복사해 `make`한다. 한글 데이터가 포함돼 있어 작은 앱 빌드보다 오래 걸린다.

PC용 라이브러리는 `BOAYO_LIBRARY=/var/tmp/boayo-sdk-host/lib/libboayo.so.1`, Python 모듈은 `PYTHONPATH=/var/tmp/boayo-sdk-host/python`으로 지정할 수 있다. 독립 `Canvas`는 WM 없이 PPM 미리보기를 저장할 수 있다.

```python
from boayo import Canvas
with Canvas() as canvas:
    canvas.clear(255)
    canvas.text(24, 24, "한글 미리보기", scale=2, paper=255)
    canvas.save_ppm("preview.ppm")
```

SDK 검사는 실제 WM의 모의 장치 모드에서 수행한다. PC 검사와 RV32 에뮬레이터 검사는 ABI·입력 전달·픽셀 복사·실행 가능성을 확인하며 실제 HDMI 지연이나 보드 처리 속도를 뜻하지 않는다. 실보드에서 확인한 항목과 측정값은 별도 결과 문서에 기록한다.
