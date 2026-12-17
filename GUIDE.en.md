# Teureum (틀음) · Windows media player

Teureum is the name displayed by Hongrangi Player on Windows. Its interface is in Korean. The Windows launcher starts mpv with a Korean subtitle converter, bookmarks, playlists and sound presets. Playback does not require an account.

## First playback

1. Open [Releases](https://github.com/gs7531-jpg/hongrangi-player/releases). For the stable version, download **HongrangiPlayer-1.5.3-Portable.zip** under Assets. For the 1.6 preview follow [the preview instructions](https://github.com/gs7531-jpg/hongrangi-player#preview).
2. Extract the entire archive to a fresh, writable folder. Keep the engine, fonts, scripts and executables together. Start **HongrangiPlayer.exe**. Portable mode keeps settings in that folder and does not require an installer.
3. Drag a local movie into the window or choose **파일 열기** (Open file). **폴더 열기** opens a folder in natural order. **주소 열기** reads the current clipboard as a media address. Use it only for a trusted direct stream.
4. Press Space to pause, double-click for full screen and press Esc to exit full screen. Right-click to open the menu.

## Find the control you need

| Task | Action |
| --- | --- |
| Go back / forward | Left / Right for 10 seconds, Ctrl + Left / Right for one minute |
| Check a cut | Pause, then use comma / period to step backward / forward |
| Adjust speed | C faster, X slower, Z normal |
| Adjust volume | Up / Down, M to mute |
| Choose subtitles | Alt + S for tracks, Alt + O to open a file, V to hide or show |
| Subtitle timing | If text appears too soon, press Alt + Right to delay it by 0.1 s. Alt + Left advances it. Slash resets the offset. |
| Sound timing | Ctrl + Up / Down to adjust. Question mark resets the offset. |
| Save a scene | Ctrl + B to add a bookmark, F6 to return to it |
| Repeat a passage | Left bracket marks A, right bracket marks B, backslash clears both |
| View or save a queue | F2 shows the queue, F5 saves or loads playlists |
| Improve dialogue | F7 opens sound options. Choose **대사 또렷하게** for clearer dialogue or **밤에 보기** for night listening. |
| Diagnose stutter | Tab shows playback statistics. Ctrl + H toggles hardware decoding. Compare the same scene twice. |
| Leave the player | Q exits with resume enabled. |

### Preview controls (1.6)

F8 or the sliders icon opens **빠른 조절**. Choose a row with Up / Down. Use Left / Right to adjust the value, 0 to reset that row and Esc to close. The rows are speed, subtitle delay, subtitle size, audio delay, brightness, contrast and saturation. The reset-all button affects those seven values. In small windows use the page arrows. F1 opens keyboard help, with Left / Right or 1–5 to switch categories.

On the home screen, × removes a recent entry from the list. It does not delete the movie or its saved playback position. Network addresses are excluded from this home list. Bookmarks and playlists are separate files and can contain paths or stream addresses.

## Korean subtitles

Put the subtitles beside the movie. For example, use `Film 1.mp4` with `Film 1.smi` or `Film 1.ko.smi`. The preview ignores `Film 10.smi` for that movie. Korean and English SAMI classes appear as separate tracks. An explicit end marker is respected. If the final line has no clear marker the preview limits that last line to six seconds. For unusually long closing credits, add an explicit clear marker. If detection fails, load the file with Alt + O.

## Troubleshooting and rollback

- For a blank picture or stuttering, try Ctrl + H and check Tab. The preview tries CPU decoding for 3840–4096 pixel-wide H.264 up to 30 fps on systems reporting at least 16 logical processors when using the default decoder setting. This is a heuristic, not a performance guarantee.
- Keep the stable copy in its own folder. To roll back, close the preview and open the stable copy. Do not replace or delete the previous configuration.
- If reporting a bug, include the version, Windows version, media format, and the shortest reproducible sequence. Keep private movies, personal file paths, access links, full logs and history files out of public posts.

[Report a problem or share feedback](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose) · [Contribute](https://github.com/gs7531-jpg/hongrangi-player/blob/main/CONTRIBUTING.md)

