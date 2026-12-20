# 틀음 · Teureum

**자막을 가리고, 방금 들은 한 문장을 내 목소리로.** Windows에서 영어나 일본어를 들을 때 원어와 번역을 나란히 확인하고, 놓친 대사를 찾아 반복할 수 있습니다.

**[Study 1 휴대용 시험판 ZIP 받기](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.6.0-study.1/Teureum-Study-1-Portable.zip)** · [설치 전 확인과 SHA-256](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0-study.1) · **[3분 체험에 참여하기](https://github.com/gs7531-jpg/hongrangi-player/issues/1)** · [F11 어학 연습 시험판 사용법](study/README.md) · [English quick start](GUIDE.en.md)

**듣기 연습**　영상을 열고 **Alt+S**로 원어를, **Alt+D**로 번역을 고릅니다. **Alt+R**로 한 문장을 반복하고 **Alt+V**로 번역을 가려 보세요.

**Study 1 시험판 전용**　**F11**에서 대사 끝에 멈추기를 켜고 **Alt+J**로 다시 듣습니다. 기존 자막에는 AI 설치가 필요 없습니다. 선택 설치하면 로컬 영어·일본어 파일을 미리 분석해 한국어 자막을 표시하고 SRT 초안을 저장합니다. 처리 중 대기와 오역이 있을 수 있습니다. [시험판 배포 안내](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0-study.1) · [시험 범위와 모델 용량](study/README.md)

<details><summary>어학 연습 메뉴 보기 · Study menu</summary>

![틀음 F11 어학 연습 메뉴와 예문](docs/study.jpg)

</details>

**처음 실행할 때** ZIP을 새 폴더에 풀고 `HongrangiPlayer.exe`를 실행하세요. 아래 **정식판 1.6.0**에는 F11 연습 메뉴가 없습니다.

**[1.6.0 설치판 받기](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.6.0/HongrangiPlayer-1.6.0-Setup.exe)**　·　**[휴대용 ZIP 받기](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.6.0/HongrangiPlayer-1.6.0-Portable.zip)**　·　[변경 기록](CHANGELOG.md)　·　[English guide](GUIDE.en.md)

![틀음에서 한영 자막과 두 개의 북마크를 표시한 재생 화면](docs/play.jpg)

<a name="preview"></a>

## 처음 재생하기

미리보기를 쓰고 계셨다면 [정식판 ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.6.0/HongrangiPlayer-1.6.0-Portable.zip)을 새 폴더에 푸세요. 1.5.3 폴더에 파일을 합칠 필요가 없습니다.

1. Windows 64비트에서 사용하세요. **설치판**은 관리자 승인이 필요합니다. **휴대용**은 쓰기 가능한 새 폴더에 ZIP을 전부 풀고 `HongrangiPlayer.exe`를 엽니다. 업데이트 전에는 기존 설정을 백업하세요.
2. `여행 1.mp4`와 `여행 1.ko.smi`처럼 영상과 자막을 같은 폴더에 두고 영상을 창으로 끌어 놓습니다. **Alt + S**로 자막을 고르고 **Alt + D**로 위쪽 자막을 추가합니다.
3. 대사를 찾을 때는 **Alt + E**로 자막 탐색기를 열고 **Ctrl + F**로 검색한 뒤 **Enter**를 누르세요. 해당 자막이 보일 때 **Alt + R**을 누르면 그 문장을 반복합니다. 한 번 더 누르면 풀립니다.

> 실행 파일에 코드 서명이 없어 Windows에서 경고가 나올 수 있습니다. [배포 페이지](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0)의 파일명과 [SHA-256 목록](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.6.0/SHA256SUMS.txt)을 확인하세요. PowerShell에서 `Get-FileHash .\HongrangiPlayer-1.6.0-Setup.exe -Algorithm SHA256`으로 내려받은 파일을 대조할 수 있습니다.

## 자주 쓰는 기능

| 하고 싶은 일 | 조작 |
| --- | --- |
| 싱크 맞추기 | **Alt + ← / →**로 0.1초씩 조정합니다. **Ctrl + Alt + S**로 이 영상에만 저장합니다. |
| 원하는 시각으로 이동 | **G**를 누르고 `1:24.5` 또는 `-5`를 입력한 뒤 **Enter**를 누릅니다. |
| 장면 남기기 | **Ctrl + B**로 북마크를 추가하고 **F6**이나 재생 막대의 파란 표식으로 돌아갑니다. |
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

Use Windows x64, PowerShell 7.2 or newer and the 64-bit .NET Framework 4.x compiler with System.Speech. Save the unmodified [v1.5.3 portable ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.5.3/HongrangiPlayer-1.5.3-Portable.zip) beside this checkout. Open PowerShell in the source root and use new destination directories.

```powershell
.\Build-Release.ps1 -BaseZip ..\HongrangiPlayer-1.5.3-Portable.zip -Destination ..\TeureumBuild
.\tests\Smoke.ps1 -PortableZip ..\TeureumBuild\HongrangiPlayer-1.6.0-Portable.zip -Destination ..\TeureumPlaybackTest
.\tests\Subtitles.ps1 -AppDir ..\TeureumPlaybackTest\portable -Destination ..\TeureumSubtitleTest -ProbeVoices
.\tests\Install.ps1 -BuildDir ..\TeureumBuild -Destination ..\TeureumSetupTest
```

The build checks the base SHA-256, reuses the released mpv engine and third-party resources, and compiles the launcher, helpers, installer and uninstaller. The engine icon and version resources are updated. The build leaves a working directory and three release files. Compiler and ZIP timestamps can change the output hashes. For a portable folder alone, use [Build-Portable.ps1](Build-Portable.ps1) with the same arguments and a different destination.

Run tests from a trusted checkout as a standard user. The smoke test creates its own media. The subtitle test exercises encodings, timestamps and file limits. The optional voice checks synthesize and load in memory without speaker output. Missing languages are reported as skipped. The setup test compiles non-elevating test runners, checks file rollback and leaves test artifacts under the supplied destination. It skips registration, shortcuts and the launch step. [Test details](docs/QA.md).

To reproduce the MP3 regression, use a trusted local FFmpeg build with `libmp3lame`. This optional check creates four seconds of seeded white noise and compares five 40 ms windows to a continuous decode. It sends the audio to files.

```powershell
.\tests\AudioSeek.ps1 -PortableZip ..\TeureumBuild\HongrangiPlayer-1.6.0-Portable.zip -FfmpegPath (Get-Command ffmpeg.exe -CommandType Application).Source -Destination ..\TeureumAudioTest
```

## 함께 개선하기 · Contributing

[1.6 사용 후기](https://github.com/gs7531-jpg/hongrangi-player/issues/1)　·　[문제 신고와 제안](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose)　·　[기여 방법](CONTRIBUTING.md)　·　[Windows 소스](src)　·　[Lua 스크립트](portable_config/scripts)　·　[단축키](portable_config/input.conf)

틀음 자체 코드는 [GPL v2 이상](LICENSE)으로 배포합니다. 외부 구성요소의 라이선스와 엔진 대응 소스는 [구성요소 고지](라이선스/NOTICE.txt)에 있습니다. Each dependency retains its own license.
