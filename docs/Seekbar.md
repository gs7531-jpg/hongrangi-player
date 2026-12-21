# 틀음 1.6.1 · 재생바 드래그 확인

작은 창에서 재생바를 끌면 창이 움직이고 전체화면에서는 누른 지점 근처에 남던 문제를 수정했습니다. 영상 위에서 창을 옮기는 동작은 유지합니다. 숫자는 Windows 한 대에서 얻은 재현 예시입니다.

| 101초짜리 H.264 영상 | 마우스를 놓은 위치 | 수정 전 | 수정 후 |
|---|---:|---:|---:|
| 480 × 300 창 | 82.86초 | 12.00초 | 82.87초 |
| 2560 × 1440 전체화면 | 82.83초 | 12.00초 | 82.87초 |

mpv 내부 입력으로 앞으로 끌기, 클릭, 빠르게 끌기, 뒤로 끌기를 각각 시험했습니다. 이전 버전은 세 가지 드래그에서 창 이동 명령을 냈고 클릭은 정상 동작했습니다. 수정 후 같은 좌표에서 네 동작 모두 목표 위치로 이동했습니다. 재생 중 숨겨진 막대에 바로 접근하기, 방향 전환, 북마크, 휠, 화면 전환도 따로 확인했습니다. 실제 마우스 기종별 검사는 포함하지 않았습니다.

### 직접 확인하기

1. 동영상을 열고 재생바 위에서 왼쪽 버튼을 누른 채 옆으로 끌어 보세요. 위아래로 조금 벗어나도 손잡이가 따라와야 합니다.
2. 손을 떼고 같은 지점을 클릭했을 때 도착하는 장면과 비교하세요. 영상 본문은 창 모드에서 여전히 끌 수 있어야 합니다.
3. 전체화면에서 같은 동작을 해 보고, 짧게 두 번 클릭하거나 반대 방향으로 빠르게 끌어 보세요.

### Reproduce with the engine

Use a disposable Windows desktop, a fresh extracted ZIP and a local 101 s clip at 15 fps. Use a new writable results folder per run. Set the child process environment variable `TEUREUM_SEEKBAR_TEST` to that folder and launch its engine with these arguments, replacing the two paths.

```text
--geometry=480x300 --pause=yes --keep-open=yes --no-resume-playback --no-save-position-on-quit --ao=null --mute=yes --no-input-terminal --media-controls=no --script="<checkout>/tests/seekbar.lua" "<video>"
```

Repeat with `--fullscreen` in place of the geometry argument. The [test](../tests/seekbar.lua) only sends internal mouse commands. It checks for playback restarts, the selected time within 130 ms and an unchanged window mode. Require all four PASS lines and a final done line in `trace.txt`, plus process exit 0. A missing result or timeout is a failure. Avoid running this test in an existing player session. For diagnosis on synthetic media, use `--msg-level=cplayer=debug` and a private log to look for unexpected `begin-vo-dragging` commands.
