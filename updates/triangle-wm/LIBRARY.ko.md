# 보아요 v19: 차분한 서재

이 문서는 v19 디자인 적용 기록이다. 최신 글꼴과 SD 이미지는 [v20 글자 가독성 개선](LEGIBILITY.ko.md)을 참고한다.

사용자가 선택한 ‘차분한 서재’ 시안을 실제 RGB332 앱 화면에 적용했다. 홈·메모·제어센터의 배치와 색을 정리하고, 설정·대시보드도 같은 색 체계를 사용한다. 별도 브라우저나 런타임 글꼴 엔진을 보드에 추가하지 않는다.

## 실제 화면에 맞춘 구성

콘텐츠 버퍼는 기존 360×240이다. 홈은 3열의 균등한 배치를 유지하며 56픽셀 받침 안에 32픽셀 아이콘을 넣는다. 메모만 따뜻한 색으로 강조하고, 나머지 받침은 무채색으로 통일했다. 앱 이름은 아이콘 아래에 둔다. 큰 보아요 이름과 시간·날짜는 홈에서만 표시한다. 인사말·설명글·수동 새로고침 버튼은 없다.

브라우저 시안의 색을 RGB332 팔레트로 맞췄다. 밝은 배경 255, 짙은 글자 37, 보조 글자 109, 무채색 받침 219, 메모 받침 250, 강조색 46을 쓴다. 앱 기본 스플래시는 41이다. 이 값은 앱 코드의 기본값이며 WM이 다른 앱의 색을 강제로 바꾸는 정책이 아니다. 터미널은 기존 어두운 화면을 유지한다.

제어센터는 정면 복귀와 전원 종료 두 동작만 크게 배치한다. 정면 복귀 아이콘은 네 모서리 표시, 종료 아이콘은 전원 기호다. 전원 종료의 두 번 확인과 5초 취소 정책은 유지한다.

홈의 단일 프로세스·단일 창, Home을 눌렀을 때 현재 시선 중앙으로 가져오는 동작, 외부 창 버튼 숨김, 앱 목록 10초 갱신도 유지한다. 실제 삼각형 외곽은 기존 BS25 타일 배치가 결정한다. 브라우저 시안의 고정 톱니 모양을 새로 그리지 않는다.

## 메모

작은 ASCII 글자를 두 배로 늘리던 본문을 Noto Sans KR에서 미리 만든 10×18픽셀 ASCII 비트맵으로 바꿨다. 12픽셀 문자 칸·20픽셀 줄 간격·26칸·7줄은 유지해 클릭과 커서 이동 좌표를 바꾸지 않았다. 본문 글꼴은 95글자, 3,420바이트이며 보드에서는 정수 픽셀 채우기만 사용한다. 원본 라이선스는 기존 `assets/NotoSansKR-OFL.txt`와 같다. 생성 조건과 해시는 `src/document_font_generated.json`, 생성 도구는 `tools/generate_document_font.py`에 있다.

저장 버튼은 차분한 초록색과 붉은색으로 저장·미저장을 구분한다. 실패하면 ‘재시도’를 표시한다. ‘저장됨’ 문구는 추가하지 않았다. 행·열은 `3/1` 형식이다. 본문 선택만 전경·배경색을 반전하고, 버튼·앱 이름의 기존 포커스 표시는 유지한다. 파일 저장·단어 선택·범위 선택·선택 교체와 빈 선택 영역 수정도 v18r1 동작을 유지한다.

한글 UI는 표시하지만 문서 편집과 터미널 입력은 여전히 ASCII 범위다. 새 한글 입력기는 추가하지 않았다.

## 화면 갱신

앱이 S/B 색을 지정하고 S 스플래시를 먼저 게시한 뒤 B와 첫 콘텐츠를 함께 공개한다. 이동은 공유 S색 타일 하나, 크기 조절은 S색으로 채운 영역을 사용한다. 변경 영역 합치기와 최신 콘텐츠 반영 경로는 그대로 사용한다. 홈의 시계와 앱 목록이 바뀌지 않으면 새 화면을 게시하지 않는다.

색과 아이콘을 정리한 작업으로, 하드웨어 지연이 줄었다고 주장하지 않는다. 글꼴은 가로로 이어진 픽셀을 묶어 채운다. 실수 연산이나 매 프레임 글꼴 변환은 필요 없다.

## 빌드와 검사

```sh
bash updates/triangle-wm/tools/validate_keyboard.sh /var/tmp/triangle-library-v19/host
bash updates/triangle-wm/tools/build_fixed.sh /var/tmp/triangle-library-v19/userland
TRIANGLE_IMAGE_PLATFORM=/var/tmp/triangle-keyboard-v16 python3 updates/triangle-wm/tools/package_fixed.py --build /var/tmp/triangle-library-v19/userland --output /var/tmp/triangle-library-v19/release --name HAEBANCHEON-library-v19.img
python3 updates/triangle-wm/tools/test_keyboard_image.py --image /var/tmp/triangle-library-v19/release/HAEBANCHEON-library-v19.img --output /var/tmp/triangle-library-v19/qemu --reference-app /var/tmp/triangle-library-v19/host/triangle-examples-host
python3 updates/triangle-wm/tools/collect_design.py --build /var/tmp/triangle-library-v19 --output /mnt/d/temp/boayo-library-v19 --image /var/tmp/triangle-library-v19/release/HAEBANCHEON-library-v19.img
```

PC에서는 실제 WM·앱 프로세스와 소켓을 사용해 홈 재사용, 앱 실행, TTY·SPI 모의 입력, 포커스 탐색, 메모 편집·저장·본문 반전, 실제 PTY 셸을 검사한다. 최종 SD 이미지의 RV32 부팅 검사에서는 홈 동작과 글꼴·앱 목록을 확인하고 메모·설정·제어센터의 출력 픽셀을 PC 기준과 비교한다.

2026-11-28 제작본은 PC 통합 검사 11항목과 RV32 교차 빌드·고정소수점 코어 검사를 통과했다. 최종 SD 이미지로 부팅한 뒤 메모·설정·제어센터의 픽셀 일치와 Home 단일 실행·현재 시선 재배치도 통과했다. 배포 파일과 검사 기록의 해시가 같고, 기록한 소스 해시도 현재 소스와 일치한다. 커널 해시는 v18r1과 같다. 결과는 `PASS_LIBRARY_V19_IMAGE_AND_BOOT`이며 실보드 측정은 아니다.

새 이미지는 `D:\temp\boayo-library-v19\HAEBANCHEON-library-v19.img`에 따로 보관한다. 버전은 `fixed-wm-library-v19`, revision은 `v19`다. 이전 v17·v18·v18r1 이미지는 보존한다. 같은 폴더의 `validation.json`, `image-manifest.json`, `qemu-result.json`, `SHA256SUMS.txt`에 결과와 해시를 모은다. 저장소 기록은 `results/library-v19.json`이다.

Linux 6.12.0-haebancheon-keyboard, 개선된 게시 드라이버, TTY·SPI·I²C와 기존 FPGA를 유지한다. 이번 작업은 이미지 파일 제작까지이며 보드에 접속하거나 실물 SD에 기록하지 않는다. HDMI 색·크기·가독성과 실제 입력 지연은 사용자가 SD를 구워 부팅한 뒤 확인한다. `/tmp/boayo-note.txt`는 재부팅하면 사라질 수 있다.
