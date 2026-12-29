# Teureum · 틀음 1.9.0 for Windows x64

Teureum is the name displayed by Hongrangi Player. The interface is in Korean. You can play local files without signing in. The player uses mpv with Korean subtitle conversion and playback controls.

In 1.6.1, drag the seek bar to move through a video. In windowed mode, drag the video itself to move the window. [Seek bar checks](https://github.com/gs7531-jpg/hongrangi-player/blob/v1.6.1/docs/Seekbar.md)

## Try one line with Study 4

Download the [portable preview](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.1-study.4) for Windows x64. Verify the SHA-256 and extract it to a separate writable folder. Run `HongrangiPlayer.exe` and open a local video with subtitles. The regular 1.9.0 release below stays available for general playback.

1. Choose the original with **Alt+S** and the translation with **Alt+D**. Hide the translation with **Alt+V**.
2. Press **Alt+P** to pause at the next line ending. Try saying the line, then press **Alt+J** to hear it again.
3. Check the meaning with **Alt+V** and continue with **Space**. **F11** opens the study menu.

These controls work without Python or model downloads. With [Python configured](study/README.md#pair), you can open matching Japanese and Korean SRT files, jump to flagged lines and save a correction with **Alt+U**. Original files are kept. [Optional local models](study/MODELS.md) can draft Korean subtitles from Japanese text or speech. They require manual setup. The preview reads ahead in local files. It can buffer, omit words or mistranslate overlapping speech. [Test scope](study/Study-4-QA.md) · [Tell us how it went](https://github.com/gs7531-jpg/hongrangi-player/issues/1).

## Open a movie

1. Get [version 1.9.0](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.9.0). For a portable setup, extract **HongrangiPlayer-1.9.0-Portable.zip** into a new writable folder. Keep its files together and start **HongrangiPlayer.exe**. The installer **HongrangiPlayer-1.9.0-Setup.exe** requires Windows administrator approval. You choose file associations in Windows.
2. The executables are unsigned. Check the download with `Get-FileHash -Algorithm SHA256` and compare it with `SHA256SUMS.txt` on the release page.
3. Drag a movie onto the player or use **파일 열기** (Open file). **폴더 열기** opens a folder. **주소 열기** reads a direct media address from the clipboard. Only open trusted addresses and playlists.
4. Move the pointer down to reveal playback controls. Click the elapsed time to jump. Right-click to open the main menu. **F1** opens six pages of shortcuts. Click the page buttons, use the wheel, or press 1 to 6. **F4** edits bindings, and **F9** opens the playback tools.

## Find a line of dialogue

Put subtitles beside the video, for example `Film 1.mp4` and `Film 1.ko.smi`. A different episode, such as `Film 10.smi`, should stay out of the list. Also supported are the subdirectories `sub`, `subs`, `subtitles` and `자막`.

Korean CP949, UTF-8 and BOM-marked UTF-16 SAMI files are supported. The converter separates language classes. For the final cue without an end marker it uses a six-second limit. Add an explicit clear marker if you need a longer final line.

| Task | Control |
| --- | --- |
| Choose subtitles | Alt + S selects a track. Alt + O loads a file. V toggles visibility. |
| Watch in two languages | Alt + D selects an upper track. Alt + V toggles that track. |
| Text appears too early | Delay the main track by 0.1 seconds with Alt + Right. Alt + Left advances it. Slash resets it. |
| Keep the offset for this movie | Ctrl + Alt + S saves the primary offset. Reset with slash and save again to remove it. Moving the file changes its identifier. |
| Adjust the upper track | Ctrl + Alt + Left or Right, Ctrl + Alt + slash to reset |
| Change size and position | Alt + equals or minus, Alt + Up or Down. Alt + Home resets both. |
| Go to a spoken line | Alt + E opens **자막 탐색기**. Ctrl + F searches. Press Enter to jump. |
| Move between lines | Ctrl + comma or Ctrl + period |
| Repeat one line | Alt + R while the subtitle is visible. Repeat the shortcut to clear. |

**Alt + T** reads visible primary text subtitles for this file. It starts off, uses the Windows default sound device and needs an installed Microsoft desktop voice for Korean or English. It synthesizes speech in memory. Pausing, muting, hiding subtitles or seeking stops the current line. A new cue interrupts a long one. The limit is 512 UTF-8 bytes per cue. Diagnostic logs can contain text and paths.

The explorer reads external, local, text-based subtitles from a drive letter. It handles converted SAMI, SubRip, WebVTT, ASS and SSA, with an 8 MiB input limit and up to 20,000 cues. It simplifies styling in the list. Embedded or image-based subtitles may only offer navigation commands. Their behavior depends on the track.

## Playback, image and sound

| Task | Control |
| --- | --- |
| Pause or go full screen | Space pauses. Double-click or Enter toggles full screen. Esc leaves it. |
| Seek | Left or Right moves 10 seconds. Hold Ctrl for one minute or Shift for five. |
| Type a time | G accepts seconds, `1:30`, `1:02:03.5` or a relative offset such as `-5`. Press Enter to go, Esc to cancel. |
| Check one frame | Comma goes back. Period or F goes forward. |
| Loop a passage | Left bracket sets A, right bracket sets B, backslash clears both. Alt with the bracket or brace keys nudges the ends. |
| Speed | C faster, X slower, Z normal |
| Small window | P switches to a small, always-on-top window. P again restores the previous mode. |
| Zoom and pan | Plus or minus changes zoom. Alt + Shift + arrows pans. 0 resets zoom and pan. |
| Panoramic video | Use Ctrl + Alt + V for monoscopic 2:1 equirectangular footage with the default GPU renderer. Alt-drag or use Alt + Shift + arrows. Plus and minus control the field of view from 40° to 120°. Press 0 to face forward at 90°. The view resets between files. Stereo layouts and headset tracking are unsupported. |
| Go to a chapter | Open F9 → 재생목록과 기록 → 챕터로 이동 for media with chapters. |
| Aspect and rotation | A cycles aspect ratio. R rotates. Ctrl + F6 through F10 chooses a ratio. Ctrl + R resets geometry and picture adjustments. |
| Save a frame | Ctrl + E includes subtitles. Ctrl + Shift + E captures the video alone. Ctrl + G chooses PNG, JPG or WebP, or a sequence of 3, 5 or 10 frames during playback. |
| Sound | Up or Down changes volume. M mutes. Ctrl + Up or Down adjusts audio delay. Question mark resets the delay. |

**F8** opens **빠른 조절** for speed, subtitle timing and size, audio delay, brightness, contrast and saturation. Drag a slider, use the wheel or press arrow keys. Press 0 to reset the current row. **모두 초기화** resets all seven rows. Narrow windows use three pages.

**F7** offers presets, dialogue enhancement and night listening. In **F10** use Left and Right to select one of ten frequency bands and Up and Down to adjust from −12 to +12 dB. Press 0 to reset a band. **내 설정 저장** (Ctrl + S) saves your curve. **불러오기** (Ctrl + O in this panel) applies it. Filters start off on a new launch.

## Cut and join videos

Press **Ctrl + X** while watching a local file. Drag on the timeline or press I and O to choose a range. Enter keeps it, X removes it, S splits and R previews the joined result. Use the Cut, Join and Split buttons at the top (or the F9 menu) to switch screens: Join merges files in the order you drag, Split divides by count, minutes, seconds, file size, chapters or scene changes. **Ctrl + Shift + X** saves the A-B range without opening the editor.

- **Lossless** export copies the original frames and re-encodes only the few frames around a cut. Files with different sizes or codecs can be joined.
- **꾸미기** (Decorate) covers faces or plates with a mosaic, blur or solid box that follows them, adds text, logos and music, mutes or bleeps a range, changes brightness and contrast, steadies shaky video, and reframes to 9:16 or 1:1 around a person you pick. Watch the whole result after tracking and drag the box where it missed.
- Each kept range can have its own speed. **자동 찾기** (Find) can fast-forward the silent parts. In the player, **Alt + K** speeds through silence while you watch.
- **대사** (Transcript) opens subtitles or transcribes speech. Delete lines to cut the video. It also translates into 13 languages and labels speakers. **요약** (Summary) drafts an overview, chapters, highlights and a quiz.
- **저장** (Save) converts H.264, HEVC and AV1, changes speed, size or rotation, meets a target file size, upscales 2× or 4×, saves GIF or WebP, or exports audio.
- The phone button beside a saved file shows a QR code for a phone on the same Wi-Fi. The link closes with the panel.

The AI functions download their parts once, only after you choose them (1.6 to 5.8 GB), then run offline on this PC. Check AI text against the original audio. [Tests](https://github.com/gs7531-jpg/hongrangi-player/blob/v1.9.0/docs/Cut.md)

## Your files

- Ctrl + B adds a bookmark. F6 lists the scenes. Click a blue flag above the seek rail to return to a scene. Closely spaced flags may merge visually. F6 retains the full list.
- F2 opens the current queue. F5 saves or loads UTF-8 M3U8 lists. Paths inside the playlist folder can be relative. Reusing a name creates a numbered copy.
- Ctrl + J manages up to eight recent local entries. Ctrl + Shift + J hides the list and pauses collection across restarts. Removing entries leaves the media and resume data intact. Resume files, saved lists and bookmarks are separate and may contain private information. Avoid sharing a used portable directory.
- Installed settings live in `%APPDATA%\HongrangiPlayer`. Portable settings live in `portable_config`. Use `user.conf` for preferences. Custom hotkeys use `input.conf` in the installed user directory or `input.user.conf` in portable mode. The default configuration remains in the application folder.
- Screenshots go to `Pictures\틀음` or the older `Pictures\홍랑이 플레이어` when it already exists. The player does not transmit usage statistics or perform automatic updates.

## Troubleshooting and rollback

- Check statistics with Tab. Try Ctrl + H to switch decoding on the same scene. Shift + B reduces processing and Shift + N restores it.
- With at least 16 logical processors, `hwdec=auto-safe` and a known frame rate, 3840–4096 pixel-wide H.264 files up to 30 fps use CPU decoding. Above 30 and up to 61 fps, the switch requires the default output and decoder options. It uses eight software decoding threads and a lighter upscaler while keeping the same renderer. Other codecs keep their normal decoder. This can increase CPU usage and power consumption. Ctrl + H switches the decoder. To opt out of automatic H.264 switching, put `script-opts-append=teureum-4k=off` in `user.conf` and restart.
- For video at least 3840 pixels wide, the player reduces post-processing. Ctrl + Alt + H restores the original picture settings for this file. Detected PQ or HLG transfer characteristics also trigger restoration.
- Back up your personal settings before upgrading. Keep each portable version in a separate directory. Close the new version to return to the old folder. A failed file swap during setup attempts to restore the previous files. If setup reports incomplete recovery, keep its recovery directory.
- [Report an issue](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose) with the version, Windows build, file type and shortest steps. Omit private files, absolute paths, account details, stream addresses and full logs.

[Korean manual](사용설명서.txt) · [Playback checks](https://github.com/gs7531-jpg/hongrangi-player/blob/v1.9.0/docs/QA.md) · [Component notices](라이선스/NOTICE.txt)
