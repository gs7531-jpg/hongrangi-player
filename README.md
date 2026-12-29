# 틀음 · Teureum

**일본어 한 문장을 놓쳤다면, 그 대사만 다시 들어 보세요.** 틀음은 원문과 한국어 자막을 함께 보고, 번역을 가리고, 방금 들은 말을 따라 할 수 있는 Windows용 오픈 소스 동영상 플레이어입니다.

[**Study 4 시험판 ZIP**](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.6.1-study.4/Teureum-Study-4-1.6.1-Portable.zip) · [릴리스와 SHA-256](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.1-study.4) · [**정식판 1.9.0**](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.9.0) · [English](GUIDE.en.md) · [기여하기](CONTRIBUTING.md)

**For learners of Japanese and English.** Replay a line, hide the translation and try saying it yourself. Study 4 adds local Japanese-to-Korean caption drafts and a way to revisit and correct uncertain lines. [Study guide](study/README.md) · [Build from source](study/BUILD.md) · [Test results and limitations](study/Study-4-QA.md)

**1.9.0 꾸미기**　자르기 창의 **꾸미기**에서 얼굴과 번호판을 따라가며 가리고, 글자와 로고, 배경 음악을 넣고, 쇼츠용 세로 화면으로 바꿉니다. 재생 중 **Alt+K**를 누르면 말 없는 곳을 빨리 넘깁니다. [기능과 시험](docs/Cut.md)

**영상 자르기 · 합치기 · 나누기**　보던 영상에서 **Ctrl+X**를 누르세요. 자르기, 합치기, 나누기를 고르면 바로 저장까지 이어집니다. 대사를 지워 영상을 자르고, 번역과 요약까지 이 PC 안에서 끝냅니다. [기능과 시험](docs/Cut.md)

**1.6.1 재생바 수정**　작은 창과 전체화면에서 재생바를 잡고 좌우로 끌어 보세요. 영상 위를 끌면 창을 옮길 수 있습니다. [수정 내용과 시험](docs/Seekbar.md)

## 한 문장을 연습하는 세 단계

1. **원문과 번역을 고릅니다.** Study 4 ZIP을 쓰기 가능한 새 폴더에 풀고 `HongrangiPlayer.exe`로 자막이 있는 동영상을 엽니다. **Alt+S**로 원어를, **Alt+D**로 한국어를 고릅니다.
2. **자막을 가리고 듣습니다.** **Alt+V**로 번역을 숨기고 **Alt+P**로 대사 끝에서 멈춥니다. 들은 대로 말해 보세요.
3. **같은 문장을 다시 듣습니다.** **Alt+J**로 다시 듣고 **Alt+V**로 뜻을 확인합니다. **Space**로 다음 대사로 넘어갑니다.

기존 자막으로 연습하는 데는 Python이나 AI가 필요 없습니다. **[직접 해 보고, 어느 대사에서 불편했는지 알려 주세요.](https://github.com/gs7531-jpg/hongrangi-player/issues/1)** 영상과 실제 대사를 올릴 필요는 없습니다.

## Study 4에서 일본어 자막을 다루는 방법

| 가지고 있는 자료 | F11에서 선택할 기능 | 준비할 것 |
|---|---|---|
| 같은 시각의 일본어와 한국어 SRT | 저장한 한·일 자막 바로 보기 → **Alt+U**로 한 줄을 고쳐 새 버전 저장 | [Python 설정](study/README.md#pair) |
| 일본어 자막만 있는 파일 | 일본어 원문 번역 저장 → 원문 시각을 유지한 한국어 SRT | [별도 번역 모델](study/MODELS.md) |
| 일본어 음성만 있는 파일 | 일본어 → 한국어로 재생 중 미리 읽기, 또는 일본어 전체 저장 | [별도 음성·번역 모델](study/MODELS.md) |

예를 들어 일본어가 **ちょっと手伝って** / **もらってもいいかな？** 두 구간으로 나뉘면, 시작과 끝을 유지한 채 **좀 도와** / **줄 수 있을까?**로 이어서 읽을 수 있습니다. [실제 시험 조건](study/Study-4-QA.md) · [원문 처리 코드](study/ja_sources.py) · [교정 창 코드](study/ReviewPane.cs)

![틀음에서 한 문장의 일본어와 한국어를 나란히 교정하는 창](docs/study-4-review.png)

*교정 창의 테스트용 예문입니다. 교정본은 별도 폴더에 저장됩니다.*

> **시험판 안내**　모델은 ZIP에 들어 있지 않습니다. 일본어 자동 번역은 수동 설정이 필요합니다. 로컬 파일을 미리 읽으므로 처음과 탐색 직후에 기다릴 수 있습니다. 겹치는 대화와 짧은 대답은 빠지거나 틀릴 수 있습니다. **F11 → 다음 확인 대사 듣기**로 원음을 확인하세요. [사용 설명서](study/Study-4.md)

## 일반 재생용 정식판 1.9.0

F11 연습 메뉴가 필요 없다면 아래 정식판을 사용하세요. 기존 설치와 시험판은 서로 다른 폴더에 둘 수 있습니다.

**[1.9.0 설치판 받기](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.9.0/HongrangiPlayer-1.9.0-Setup.exe)**　·　**[휴대용 ZIP 받기](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.9.0/HongrangiPlayer-1.9.0-Portable.zip)**　·　[변경 기록](CHANGELOG.md)　·　[English guide](GUIDE.en.md)

![틀음에서 한영 자막과 두 개의 북마크를 표시한 재생 화면](docs/play.jpg)

<a name="preview"></a>

## 처음 재생하기

미리보기를 쓰고 계셨다면 [정식판 ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.9.0/HongrangiPlayer-1.9.0-Portable.zip)을 새 폴더에 푸세요. 1.5.3 폴더에 파일을 합칠 필요가 없습니다.

1. Windows 64비트에서 사용하세요. **설치판**은 관리자 승인이 필요합니다. **휴대용**은 쓰기 가능한 새 폴더에 ZIP을 전부 풀고 `HongrangiPlayer.exe`를 엽니다. 업데이트 전에는 기존 설정을 백업하세요.
2. `여행 1.mp4`와 `여행 1.ko.smi`처럼 영상과 자막을 같은 폴더에 두고 영상을 창으로 끌어 놓습니다. **Alt + S**로 자막을 고르고 **Alt + D**로 위쪽 자막을 추가합니다.
3. 대사를 찾을 때는 **Alt + E**로 자막 탐색기를 열고 **Ctrl + F**로 검색한 뒤 **Enter**를 누르세요. 해당 자막이 보일 때 **Alt + R**을 누르면 그 문장을 반복합니다. 한 번 더 누르면 풀립니다.

> 실행 파일에 코드 서명이 없어 Windows에서 경고가 나올 수 있습니다. [배포 페이지](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.9.0)의 파일명과 [SHA-256 목록](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.9.0/SHA256SUMS.txt)을 확인하세요. PowerShell에서 `Get-FileHash .\HongrangiPlayer-1.9.0-Setup.exe -Algorithm SHA256`으로 내려받은 파일을 대조할 수 있습니다.

## 자주 쓰는 기능

| 하고 싶은 일 | 조작 |
| --- | --- |
| 싱크 맞추기 | **Alt + ← / →**로 0.1초씩 조정합니다. **Ctrl + Alt + S**로 이 영상에만 저장합니다. |
| 원하는 시각으로 이동 | **G**를 누르고 `1:24.5` 또는 `-5`를 입력한 뒤 **Enter**를 누릅니다. |
| 장면 남기기 | **Ctrl + B**로 북마크를 추가하고 **F6**이나 재생 막대의 파란 표식으로 돌아갑니다. |
| 자르기 · 합치기 · 나누기 | **Ctrl + X**로 창을 엽니다. **F9** 메뉴에는 셋이 따로 있습니다. **Ctrl + Shift + X**는 반복 구간을 바로 저장합니다. |
| 가리기 · 글자 · 음악 · 세로 화면 | **Ctrl + X**로 창을 열고 **꾸미기**를 누릅니다. |
| 말 없는 곳 빨리 넘기기 | **Alt + K**로 켜고 끕니다. 말이 나오면 원래 속도로 돌아옵니다. |
| 구간 반복 | `[`와 `]`로 구간을 정하고 `\`로 해제합니다. |
| 자막 읽어 주기 | **Alt + T**로 현재 영상에서만 켭니다. Windows 기본 출력과 설치된 한국어·영어 데스크톱 음성을 사용합니다. |
| 360° 영상 | **Ctrl + Alt + V**로 단안 파노라마를 열고 **Alt**를 누른 채 끌어 시선을 돌립니다. **0**으로 정면을 봅니다. |
| 화면 저장 | **Ctrl + E**는 자막 포함, **Ctrl + Shift + E**는 원본 영상입니다. **Ctrl + G**에서 형식과 연속 저장을 고릅니다. |
| 작은 창·최근 목록 | **P**로 미니 모드를 전환합니다. **Ctrl + J**로 목록을 관리하고 **Ctrl + Shift + J**로 기록을 중단하거나 재개합니다. |
| 세부 설정 | **F8**로 배속·싱크·화면을 조절합니다. **F9**는 재생 도구, **F10**은 10밴드 이퀄라이저, **F1**은 도움말입니다. |

![실제 영상과 자막을 보며 조절하는 F8 패널](docs/control.jpg)

[시작 화면](docs/home.png)　·　[대사 목록](docs/cues.jpg)　·　[이퀄라이저](docs/equalizer.jpg)　·　[한글 사용설명서](사용설명서.txt)　·　[재생·설치 시험 결과](docs/QA.md)

- 자막 탐색기는 드라이브에 있는 외부 텍스트 자막을 읽습니다. 변환된 SMI, SRT, VTT, ASS, SSA를 지원하며 입력 크기는 최대 8 MiB, 목록은 최대 2만 건입니다.
- 일부 PC에서는 4K H.264 재생 시 CPU 사용량이 늘 수 있습니다. [자동 전환 조건과 해제 방법](GUIDE.en.md#troubleshooting-and-rollback)을 확인하세요.
- 설치판은 `%APPDATA%\HongrangiPlayer`에, 휴대용은 `portable_config`에 설정을 둡니다. 최근 목록을 꺼도 이어보기와 북마크는 남습니다. 개인 폴더와 감상 기록은 공개하지 마세요.

## Build

Teureum is an mpv-based Windows x64 player with a Korean interface. The [English guide](GUIDE.en.md) covers playback, subtitle search, settings and rollback.

Use Windows x64, PowerShell 7.2 or newer and the 64-bit .NET Framework 4.x compiler with System.Speech. Save the unmodified [v1.5.3 portable ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.5.3/HongrangiPlayer-1.5.3-Portable.zip) and [cut-tools-1-win-x64.zip](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.9.0/cut-tools-1-win-x64.zip) (unmodified FFmpeg and Real-ESRGAN binaries) beside this checkout. Open PowerShell in the source root and use new destination directories.

```powershell
.\Build-Release.ps1 -BaseZip ..\HongrangiPlayer-1.5.3-Portable.zip -CutTools ..\cut-tools-1-win-x64.zip -Destination ..\TeureumBuild
.\tests\Smoke.ps1 -PortableZip ..\TeureumBuild\HongrangiPlayer-1.9.0-Portable.zip -Destination ..\TeureumPlaybackTest
.\tests\Subtitles.ps1 -AppDir ..\TeureumPlaybackTest\portable -Destination ..\TeureumSubtitleTest -ProbeVoices
.\tests\Install.ps1 -BuildDir ..\TeureumBuild -Destination ..\TeureumSetupTest
```

The build checks both SHA-256 values, reuses the released mpv engine and third-party resources, and compiles the launcher, helpers, installer and uninstaller. The engine icon and version resources are updated. The build leaves a working directory and three release files. Compiler and ZIP timestamps can change the output hashes. For a portable folder alone, use [Build-Portable.ps1](Build-Portable.ps1) with the same arguments and a different destination.

Run tests from a trusted checkout as a standard user. The smoke test creates its own media. The subtitle test exercises encodings, timestamps and file limits. The optional voice checks synthesize and load in memory without speaker output. Missing languages are reported as skipped. The setup test compiles non-elevating test runners, checks file rollback and leaves test artifacts under the supplied destination. It skips registration, shortcuts and the launch step. [Test details](docs/QA.md).

To reproduce the MP3 regression, use a trusted local FFmpeg build with `libmp3lame`. This optional check creates four seconds of seeded white noise and compares five 40 ms windows to a continuous decode. It sends the audio to files.

```powershell
.\tests\AudioSeek.ps1 -PortableZip ..\TeureumBuild\HongrangiPlayer-1.9.0-Portable.zip -FfmpegPath (Get-Command ffmpeg.exe -CommandType Application).Source -Destination ..\TeureumAudioTest
```

## 함께 개선하기 · Contributing

[듣기 연습 사용 후기](https://github.com/gs7531-jpg/hongrangi-player/issues/1)　·　[문제 신고와 제안](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose)　·　[기여 방법](CONTRIBUTING.md)　·　[Windows 소스](src)　·　[Lua 스크립트](portable_config/scripts)　·　[단축키](portable_config/input.conf)

틀음 자체 코드는 [GPL v2 이상](LICENSE)으로 배포합니다. 외부 구성요소의 라이선스와 엔진 대응 소스는 [구성요소 고지](라이선스/NOTICE.txt)에 있습니다. Each dependency retains its own license.
