# 틀음 변경 기록 · Changelog

## [1.9.0 · 꾸미기와 빨리 넘기기](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.9.0) · 2026-12-29

- 자르기 창에 **꾸미기**를 더했습니다. 모자이크, 흐리게, 색으로 덮기가 얼굴이나 번호판을 따라갑니다. 글자, 로고, 배경 음악, 소리 끄기, 삐 소리도 넣습니다.
- 화면을 쇼츠용 세로 9:16, 정사각, 가로로 바꿉니다. 고른 사람을 따라가며 담을 수 있습니다. 밝기, 대비, 색 진하기, 손떨림 줄이기와 어둡게 또는 하얗게 넘어가는 효과도 있습니다.
- 무손실로 저장하면 꾸민 부분만 다시 만들고 나머지는 원본 그대로 옮깁니다.
- 구간마다 속도를 따로 정합니다. 말 없는 곳을 잘라내는 대신 4배로 빨리 감을 수 있습니다. 재생 중에는 **Alt+K**로 말 없는 곳을 빨리 넘깁니다.
- 새기는 자막의 모양 다섯 가지와 말하는 단어 강조, GIF·WebP 저장, 미리보기 속도(`[`, `]`)를 더했습니다.
- Masks that follow faces, text, logos, music, vertical reframing, color, stabilization, fades, per-range speed, silence skipping while watching (Alt+K), caption styles and GIF/WebP export. Lossless export re-encodes only the decorated parts.

## [1.8.1 · 화질 키우기와 색 수정](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.8.1) · 2026-12-28

- **AI로 2배·4배 키우기**가 저장 단계에서 실패하던 문제를 고쳤습니다. 1.7.0부터 1.8.0까지 해당합니다.
- 색 규격이 적혀 있지 않은 영상의 크기를 바꾸면 색이 조금 달라지던 문제를 고쳤습니다. H.265 파일의 머리말에도 색 규격을 바르게 적습니다.
- H.265로 합칠 때 크기나 색 규격이 다른 둘째 파일의 색이 달라지던 문제와, RGB로 저장된 영상을 저장하지 못하던 문제를 고쳤습니다.
- Fixed AI upscaling, which failed on save in 1.7.0 to 1.8.0, a color shift when resizing videos without color tags or joining mixed files as H.265, and saving RGB videos.

## [1.8.0 · 자르기, 합치기, 나누기](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.8.0) · 2026-12-28

- 자르기 창에 **자르기, 합치기, 나누기** 화면을 따로 두었습니다. 영상 없이 열면 셋 가운데 고르는 첫 화면이 나옵니다. **F9** 메뉴와 오른쪽 클릭 메뉴에도 셋이 따로 있습니다.
- 합치기: 여러 파일을 한꺼번에 고르고, 줄을 끌거나 이름순·날짜순으로 순서를 정합니다. 영상을 원본 그대로 합칠지 다시 만들지 저장하기 전에 보여 줍니다.
- 나누기: 개수, 분, 초, 용량, 챕터, 장면 전환으로 나눕니다. 여러 파일을 넣으면 파일마다 제 이름으로 저장합니다.
- 화면 사진(C), 크게 보기(F11), 시간표 저장, 원본 파일의 날짜 유지를 더했습니다.
- Separate Cut, Join and Split screens. Split by count, time, file size, chapters or scene changes; reorder joins by dragging, name or date.

## [1.7.1 · 작업 파일 보안 수정](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.7.1) · 2026-12-27

- 자르기 작업 파일(`.teureumcut`)에 다른 컴퓨터의 주소가 적혀 있으면 열지 않습니다. 남이 만든 작업 파일을 여는 것만으로 그 컴퓨터에 접속해 Windows 로그인 정보의 해시를 보낼 수 있던 문제를 고쳤습니다. 1.7.0을 받았다면 1.7.1로 바꾸세요.
- Project files that point to another computer are refused, which prevents a forced SMB sign-in (NTLM hash leak) in 1.7.0.

## [1.7.0 · 영상 자르기와 이어 붙이기](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.7.0) · 2026-12-27

- **Ctrl+X**로 보던 영상을 바로 자르고 이어 붙입니다. 무손실 저장은 고른 프레임에서 정확히 자르고, 자른 자리의 몇 프레임만 다시 만듭니다. 크기와 코덱이 다른 파일도 하나로 잇습니다. **Ctrl+Shift+X**는 반복 구간을 창 없이 저장합니다.
- 대사를 골라 지우면 영상도 같이 잘립니다. 말소리 받아쓰기, 화자 구분, 13개 언어 번역, 요약·챕터·명장면·퀴즈를 이 PC 안에서 처리합니다. 필요한 AI는 처음 쓸 때 골라서 내려받습니다.
- 말 없는 곳, 군말, 장면 전환, 검은 화면을 찾아 덜어 냅니다. 코덱·크기·배속·목표 용량 변환, AI로 2배·4배 키우기, 소리만 뽑기, 자막 새기기를 지원합니다.
- 저장한 파일은 QR로 같은 와이파이의 휴대폰에 보냅니다.
- FFmpeg과 Real-ESRGAN이 들어가 내려받는 크기가 커졌습니다. [시험 범위](docs/Cut.md)
- Cut and join videos from the player with frame-accurate lossless export, transcript editing, local translation, speaker labels and summaries. [Details](docs/Cut.md)

## [1.6.1 · 재생바 드래그 수정](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.1) · 2026-12-21

- 작은 창에서 재생바 대신 창이 끌려가거나 전체화면에서 탐색이 끊기던 문제를 고쳤습니다. 영상 본문으로 창을 옮기는 동작은 유지합니다.
- 재생바를 잡을 수 있는 범위를 위아래로 넓혔습니다. 드래그 중 손잡이와 시간이 마우스를 따라가고, 버튼을 놓으면 해당 시각으로 이동합니다.
- [Study 4 수정판](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.1-study.4)에도 같은 수정이 들어갔습니다. 일본어 자막 처리와 모델 설정은 그대로입니다.
- Fixed interrupted timeline dragging in both windowed and fullscreen playback. [Reproduction and results](https://github.com/gs7531-jpg/hongrangi-player/blob/v1.6.1/docs/Seekbar.md)

## [Study 4 · 어학 연습 시험판](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0-study.4) · 2026-12-21

- 정확한 일본어 자막이 있다면 원문 시각을 유지해 한국어 SRT를 만듭니다. 음성으로 작업할 때는 재생용 미리 읽기와 파일 전체 저장을 나눴습니다.
- 불확실한 대사는 따로 표시합니다. **F11 → 다음 확인 대사 듣기**로 다시 듣고 저장한 자막을 **Alt+U**로 고칩니다. 교정 전 자막과 이전 버전은 그대로 남습니다.
- 기존 자막을 반복해서 듣는 기능은 모델 없이 사용할 수 있습니다. 자동 자막은 [모델 준비](study/MODELS.md)가 필요합니다. [검증 범위와 알려진 한계](study/Study-4-QA.md)
- The stable 1.6.0 downloads are unchanged. Study 4 is a portable prerelease. [English quick start](GUIDE.en.md)

## 1.6.0 · 2026-12-18

**한영 자막을 함께 보면서 원하는 대사를 찾아 반복할 수 있습니다.** Windows 64비트용 [설치판과 휴대용 ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0)을 제공합니다. [한글 사용설명서](사용설명서.txt)와 [English guide](GUIDE.en.md)에 단축키와 설정이 정리되어 있습니다.

### 재생과 탐색

- 시작 화면에서 파일, 폴더, 미디어 주소를 열고 최근 목록을 관리합니다. Ctrl+J로 목록을 비우고 Ctrl+Shift+J로 기록을 일시 중단할 수 있습니다. 이어보기와 북마크는 따로 관리합니다.
- 재생 막대에서 10초 이동, 시간 입력, 배속 변경, 화면 저장과 전체 화면 전환을 할 수 있습니다. 파란 북마크 표식과 반복 구간을 추가했습니다. 표시할 수 있는 단추 수는 창 크기에 따라 달라집니다.
- 끝부분에서 종료한 파일의 시작 위치를 첫 프레임 전에 정합니다. 이어보기를 꺼도 지정한 시작 시각이 0초로 바뀌던 문제를 수정했습니다.
- F5로 재생목록을 열 때 실행기가 Windows 문서 폴더 위치를 전달합니다. 폴더 확인과 생성 과정에서 PowerShell을 시작하던 대기 시간을 줄였습니다.
- G에서 시각이나 상대 이동량을 입력하고 P로 미니 모드를 전환합니다. F1 도움말은 여섯 분류로 나눴습니다. F9에 재생 도구를 모았습니다.

### 자막과 음향

- Alt+D로 보조 자막을 고릅니다. 주·보조 싱크를 따로 조절하고 Ctrl+Alt+S로 이 영상의 주 자막 싱크를 저장할 수 있습니다.
- Alt+E로 외부 텍스트 자막의 대사 목록을 열고 Ctrl+F로 검색합니다. Alt+R로 현재 문장을 반복합니다.
- Alt+T로 현재 파일의 주 자막을 읽습니다. Windows 기본 소리 장치와 PC에 설치된 한국어 또는 영어 데스크톱 음성을 씁니다.
- 로컬 MP3를 정밀 탐색할 때 앞쪽 음성 데이터도 함께 읽어 이동 직후 소리가 약해지는 문제를 수정했습니다.
- 1화에 10화 자막이 섞이거나 마지막 SMI 문장이 남는 현상을 수정했습니다. BOM이 있는 UTF-16 SMI도 변환합니다. 영상을 바꾸거나 닫으면 변환용 임시 파일을 정리합니다.
- F8에서 배속, 자막 싱크와 크기, 소리 싱크, 밝기, 대비, 채도를 조절합니다. 기본 비율의 넓은 창에서 자막을 보면서 조정할 수 있도록 영상을 옆으로 배치합니다.
- F10에 10밴드 이퀄라이저와 개인 설정 저장·불러오기를 추가했습니다. EQ 처리 중 과도한 신호를 제한하고 야간 효과의 출력 샘플링을 조정했습니다.

### 화면, 성능과 업데이트

- 화면 확대·이동, 비율 전환, 자막 포함·제외 캡처와 연속 저장을 추가했습니다. 같은 시각을 여러 번 저장해도 일련번호로 구분합니다.
- Ctrl+Alt+V로 단안 360° 영상을 봅니다. Alt를 누르고 끌어서 시야를 돌립니다. F9에서 챕터를 고를 수 있습니다.
- 4K 후처리 부하를 낮추고 일부 PC의 4K H.264 영상에서 소프트웨어 디코딩을 선택합니다. 4K 60fps와 일반 영상을 넘나들 때 같은 출력기를 유지합니다. Ctrl+Alt+H로 이 영상의 원래 화질 설정을 복원합니다. [적용 조건과 해제 방법](GUIDE.en.md#troubleshooting-and-rollback)을 확인하세요.
- 개인 단축키 파일을 존중하면서 새 기능을 보완합니다. 업데이트할 때 설치 목록과 내장 파일의 해시를 확인합니다. 파일 교체 실패 시 이전 파일을 복구하도록 변경했습니다.
- Windows 파일 속성에 재생 엔진의 원본 이름이 올바르게 표시됩니다. 빌드할 때 실행 파일 6개의 이름과 버전을 검사합니다.
- 공개된 1.5.3 기반 ZIP으로 두 배포본을 빌드할 수 있습니다. 엔진 실행 코드는 이전과 같습니다. [소스와 재현 시험](https://github.com/gs7531-jpg/hongrangi-player/tree/v1.6.0)도 공개합니다.

This release adds dual subtitles, dialogue search, offline subtitle narration, sentence loops, 360° viewing, a ten-band equalizer, quick controls, time entry, scene flags, burst capture and safer updates. The source contains build scripts and a headless playback test.

## 1.5.3 and earlier

[Tagged releases and original notes](https://github.com/gs7531-jpg/hongrangi-player/releases) · [1.5.3 source snapshot](https://github.com/gs7531-jpg/hongrangi-player/tree/e235049aa8977b48cada1253c88f40f59d83c6d9)

