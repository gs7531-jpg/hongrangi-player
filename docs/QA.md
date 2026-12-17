# Playback checks · 1.6 preview

[Source tested](https://github.com/gs7531-jpg/hongrangi-player/tree/7f2eb2cc3d204635b99075000cba27f3395f5cb9) · [Portable build](../README.md#preview) · [Report a different result](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose)

## 확인 결과

Windows 11 Home 한 대에서 합성 시험 영상을 사용했습니다. 안정판과 미리보기를 서로 다른 폴더에서 실행했습니다. 소리를 출력하지 않아 음질과 실제 입 모양 동기화는 평가하지 않았습니다.

| Check | Result |
| --- | --- |
| Rebuilt preview, 960 × 540 | 27 of 27 assertions passed |
| Rebuilt preview, 480 × 300 | 26 of 26 passed. The coordinate-specific plus button check was only run at 960 × 540. |
| 1.5.3 plus the public preview configuration, 960 × 540 | 27 of 27 passed |
| Portable launcher, 1120 × 630 | A synthetic file played. F8 changed speed and subtitle delay. After stopping, removing the recent entry cleared the list. The home footer stayed readable. |
| Format smoke tests | Playback time advanced for H.264/AAC in MP4, HEVC/AAC in MKV, VP9/Opus in WebM and standalone FLAC. |

The counts repeat many checks at two sizes. They are not counts of independent users or distinct features. Playback used mpv gpu-next on an isolated Windows desktop with audio routed to the null output. Input events were sent inside the player. F1, F2 and F7 were checked visually. Long playback, audio devices, HDR, network streams, the installer, other GPUs and a head-to-head comparison with another player remain untested.

## Repeat the subtitle checks

1. Put a 13-second movie named `Film 1.mp4` in a disposable folder. Save this UTF-8 sample as `Film 1.smi`.

```html
<SAMI><BODY>
<SYNC Start=0><P Class=KRCC>여름의 끝<P Class=ENCC>Summer
<SYNC Start=2200><P Class=KRCC>마지막 장면<P Class=ENCC>Goodbye
</BODY></SAMI>
```

2. Put a second subtitle named `Film 10.smi` next to it with a different Korean line. The stable version loaded that unrelated track here. The preview should offer exactly the two languages for Film 1. The Korean text should read **여름의 끝** at 1 s, **마지막 장면** at 3 s and be empty at 9.5 s.
3. Try a single Korean cue with a clear marker at 10 s. It should still be visible at 8 s. Test a CP949 Korean SAMI file and a UTF-8 SRT separately. For automated seeks, wait for playback-restart before sampling the subtitle.
4. Pause and check that the transport does not cover the text. In F8 use the arrows to change each of the seven rows, then 0 to reset it. On a small window step through the pages. Try the speed plus button on a normal window. Set A near 2 s, B near 4 s and clear both with backslash.

## Short 4K comparison

The same machine used an i5-14600KF and RTX 4070. With FFmpeg installed, these commands create synthetic inputs in an empty directory.

```text
ffmpeg -f lavfi -i testsrc2=s=1280x720:r=24:d=13 -f lavfi -i sine=frequency=350:duration=13 -c:v libx264 -crf 22 -preset ultrafast -threads 3 -c:a aac "Film 1.mp4"
ffmpeg -i "Film 1.mp4" -t 4 -c:a aac -vf scale=3840x2160 -c:v libx264 -threads 4 -preset ultrafast -crf 26 ultra.mp4
```

Load the 3840 × 2160, 24 fps clip three times per build at 960 × 540. Compare mpv's `frame-drop-count` and `hwdec-current` at playback time 2.875 s, with `--ao=null --mute=yes` and no resume. This counter measures presentation drops.

| Build | Decoder observed | Dropped frames in trials 1, 2, 3 |
| --- | --- | --- |
| 1.5.3 | d3d11va | 42, 42, 41 |
| 1.6 preview | software | 0, 0, 0 |

The preview changes both decoding and post-processing. This short test does not isolate their contributions or predict results on other systems. The CPU path can use more power. See [the selection rule](../GUIDE.en.md#troubleshooting-and-rollback) and use Ctrl + H to compare on your hardware.
