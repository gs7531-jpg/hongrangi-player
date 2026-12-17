# 틀음 · Teureum

**한글 자막으로 영화를 볼 때 자주 쓰는 기능을 모은 Windows 플레이어입니다.** 같은 폴더의 SMI 자막을 찾아 언어별로 나누고, 키보드로 싱크를 맞추거나 원하는 대사를 구간 반복할 수 있습니다.

[안정판 1.5.3 다운로드](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.5.3) · [1.6 미리보기](#preview) · [English guide](GUIDE.en.md) · [문제 신고 및 의견](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose)

![틀음 1.6 미리보기의 실제 시작 화면](docs/home.png)

## 처음 재생하기

1. [휴대용 ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.5.3/HongrangiPlayer-1.5.3-Portable.zip)을 새 폴더에 전부 풀고 **HongrangiPlayer.exe**를 엽니다. 설치판은 [Releases](https://github.com/gs7531-jpg/hongrangi-player/releases)에서 받을 수 있습니다.
2. 영상 옆에 같은 이름으로 자막을 둡니다. 예를 들어 `여행 1.mp4`와 `여행 1.ko.smi`입니다. 영상을 창으로 끌어 놓습니다.
3. **Alt + S**로 자막을 선택하고 **Alt + ← / →**로 0.1초씩 맞춥니다. **[** 와 **]** 로 구간을 설정한 뒤 **\\** 로 반복을 해제합니다.

## Preview

**1.6 미리보기**에는 최근 재생 목록, 일시정지 시 자막 여백 조정, F8 빠른 조절과 F1 도움말이 들어 있습니다. 1화에 10화 자막이 섞이던 문제도 고쳤습니다. [변경 기록](CHANGELOG.md)과 [실제 시험 범위](docs/QA.md)를 확인하세요.

**컴파일 없이 체험하기**  
[1.5.3 휴대용 ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.5.3/HongrangiPlayer-1.5.3-Portable.zip)과 [검증한 1.6 소스 ZIP](https://github.com/gs7531-jpg/hongrangi-player/archive/7f2eb2cc3d204635b99075000cba27f3395f5cb9.zip)을 각각 새 폴더에 풉니다. 소스 안의 **portable_config** 폴더를 **HongrangiPlayer.exe가 있는 폴더**로 복사해 같은 이름의 파일만 덮어씁니다. 기존 폴더에 합쳐야 글꼴과 uosc가 남습니다. 실행 파일 버전은 1.5.3으로 표시됩니다. 영상을 연 뒤 F8로 적용을 확인하세요. 개인 설정이 있는 폴더는 그대로 두세요.

**Build the portable preview**  
Teureum is a Korean-language Windows player built on mpv. To try the UI without compiling, merge the source archive's `portable_config` into a **fresh** extracted 1.5.3 Portable folder. Keep the original fonts and uosc files. This leaves the 1.5.3 executables in place.

To build the 1.6 executables, open PowerShell 7.2 or newer in the source root on 64-bit Windows with the .NET Framework 4.x compiler. Save the original [portable ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.5.3/HongrangiPlayer-1.5.3-Portable.zip) beside the source directory and run

```powershell
.\Build-Portable.ps1 -BaseZip ..\HongrangiPlayer-1.5.3-Portable.zip -Destination ..\TeureumPreview
```

Choose a new destination. The script verifies the base archive, compiles the launcher and picker, and updates the engine's icon and version resources. It reuses the released mpv binary, fonts and uosc. It does not install the player or register file types. The older `src/build.ps1` packaging script depends on the original distribution workspace.

## 함께 개선하기 · Contributing

- **사용자** — [문제나 의견을 남겨 주세요](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose). 버전과 재현 순서만으로도 도움이 됩니다. 개인 영상과 전체 경로는 올리지 마세요.
- **Contributors** — [Contribution guide](CONTRIBUTING.md) · [Playback checks](docs/QA.md) · [Changelog](CHANGELOG.md).
- **Source** — [Windows launcher and tools](src) · [Lua scripts](portable_config/scripts) · [Key bindings](portable_config/input.conf) · [1.5.3 source snapshot](https://github.com/gs7531-jpg/hongrangi-player/tree/e235049aa8977b48cada1253c88f40f59d83c6d9).

틀음 자체 코드는 [GPL v2 이상](LICENSE)으로 배포합니다. 외부 구성요소의 라이선스와 엔진 대응 소스는 [구성요소 고지](라이선스/NOTICE.txt)에 있습니다. The license for each dependency is listed in the notice.
