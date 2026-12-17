# 틀음 · Hongrangi Player

Windows용 무료 동영상 플레이어입니다. 한국어 SMI 자막을 고르고, 다시 볼 장면에 이름과 메모를 남기고, 영화 속 대사를 더 또렷하게 들을 수 있습니다. 재생 엔진은 [mpv](https://github.com/mpv-player/mpv)를 사용합니다.

**[최신 버전 받기](https://github.com/gs7531-jpg/hongrangi-player/releases/latest)** · [버전별 변경 기록](https://github.com/gs7531-jpg/hongrangi-player/releases) · [문제 신고 및 소스 요청](https://github.com/gs7531-jpg/hongrangi-player/issues)

> **English** — A Windows video player built on mpv with Korean SMI subtitle selection, named scene bookmarks and dialogue enhancement. This repository hosts releases. The **Portable ZIP** includes the C# source in `src/`, Lua scripts in `portable_config/scripts/` and license notices in `라이선스/NOTICE.txt`. The player's own code is distributed under GPL-2.0-or-later.

## 설치와 사용

릴리스 페이지의 **Assets**에서 사용 방식에 맞는 파일을 고르세요.

- **설치형** — `HongrangiPlayer-<버전>-Setup.exe`
- **휴대용** — `HongrangiPlayer-<버전>-Portable.zip`의 압축을 풀고 `HongrangiPlayer.exe`를 실행하세요. 사용법은 `사용설명서.txt`에 있습니다.

| 하고 싶은 일 | 조작 |
| --- | --- |
| 지금 보는 장면 저장 | `Ctrl+B`로 이름을 붙여 저장합니다. |
| 저장한 장면 다시 보기 | `F6`에서 북마크를 선택합니다. 이름과 메모도 바꿀 수 있습니다. |
| 대사가 작거나 효과음이 클 때 | `F7`에서 ‘대사 또렷하게’ 또는 ‘밤에 보기’를 켭니다. |

## 소스 코드와 라이선스

이 저장소는 공식 배포처입니다. **소스는 각 릴리스의 휴대용 ZIP에 포함됩니다.** GitHub가 자동으로 만드는 `Source code (zip)`에는 이 저장소의 문서만 들어 있습니다.

[1.5.3 릴리스](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.5.3)에서 [휴대용 ZIP](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.5.3/HongrangiPlayer-1.5.3-Portable.zip)을 받으면 다음 파일을 확인할 수 있습니다.

| ZIP 안의 경로 | 내용 |
| --- | --- |
| `src/Launcher.cs`, `src/Picker.cs` | 실행기와 파일 선택 창 |
| `src/Setup.cs`, `src/Uninstall.cs`, `src/build.ps1` | 설치·제거 프로그램과 빌드 스크립트 |
| `portable_config/scripts/hongrangi-smi.lua` | SMI 자막 처리 |
| `portable_config/scripts/hongrangi-bookmarks.lua` | 장면 북마크 관리 |
| `portable_config/scripts/hongrangi-sound.lua` | 음향 설정 |
| `라이선스/NOTICE.txt` | 구성 요소별 출처, 라이선스 및 대응 소스 안내 |

틀음 자체 파일은 **GPL v2 이상**으로 배포합니다. mpv, uosc, thumbfast, 글꼴 등에는 각 구성 요소의 라이선스가 적용됩니다. 1.5.3에 사용한 mpv 엔진의 대응 소스 묶음은 [1.2.5 릴리스](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.2.5)의 `hongrangi-player-1.2.5-engine-source.tar`입니다.

## 주요 변경 기록

- [1.4.0](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.4.0) — 대사 강조, 야간 시청 모드, 음향 프리셋 추가
- [1.3.1](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.3.1) — 메뉴에서 글자 키를 눌렀을 때 검색창이 열리던 문제 수정
- [1.3.0](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.3.0) — 이름과 메모를 붙이는 장면 북마크 추가
- [1.2.5](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.2.5) — SMI 자막 언어 표시와 재선택 문제 수정

## 문제를 알려 주실 때

[Issues](https://github.com/gs7531-jpg/hongrangi-player/issues)에 틀음 버전, Windows 버전, 설치형·휴대용 여부, 재현 순서와 기대한 동작을 적어 주세요. 자막 문제라면 자막 형식과 언어도 알려 주세요. 개인 파일 경로나 공유 권한이 없는 영상은 올리지 마세요.
