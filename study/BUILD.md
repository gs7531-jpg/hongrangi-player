# Study 4 · Build and verify

[Tagged source](https://github.com/gs7531-jpg/hongrangi-player/tree/v1.6.1-study.4) · [Stable 1.6.1 base](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.1) · [Study 4 release](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.1-study.4) · [Test notes](Study-4-QA.md)

**정식판의 파일은 그대로 두고 새 폴더에 연습 기능을 추가합니다.** `Build-Study.ps1`은 과거 Study 1의 파일 목록만 포함합니다. Study 4 전체를 만들 때는 아래 절차를 사용합니다.

## Assemble a portable copy

1. Obtain a clean checkout of `v1.6.1-study.4`. Use the [stable build instructions](../README.md#build) to inspect the base. For the matching distributed binaries, verify the 1.6.1 portable ZIP before extracting to an empty writable folder. Compare its hash with [SHA256SUMS.txt](https://github.com/gs7531-jpg/hongrangi-player/releases/download/v1.6.1/SHA256SUMS.txt) from the stable release.
2. Copy `portable_config/scripts/hongrangi-study.lua` and the `study` folder from this tag to the same paths under that new folder. Include all the Python modules, both TSV files, notices and documentation. The source tree contains no prebuilt correction helper. Keep personal settings, histories and models outside the ZIP.
3. For **Alt+U**, compile [ReviewPane.cs](ReviewPane.cs) in the new folder. Use a trusted Windows x64 .NET Framework 4.x compiler and the base icon. In PowerShell, from the folder containing `HongrangiPlayer.exe`, check that the output name is unused first.

```powershell
$compiler = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $compiler /nologo /utf8output /codepage:65001 /optimize+ /warn:4 /target:winexe /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll /r:System.dll /r:System.Core.dll /r:System.Web.dll /win32icon:hongrangi.ico /out:study\pane-x2.exe study\ReviewPane.cs
Get-FileHash -Algorithm SHA256 -LiteralPath .\study\pane-x2.exe
```

4. Verify successful compilation, review the source and rename your own output to `study\ReviewPane.exe`. The released helper has SHA-256 `51c771f5d8e8cebca0fe47af666aa936e6a49c8e898d60bdc79a15d593a9a1db`. The compiler embeds a build timestamp and module identifier. If building from reviewed source, record your **own build's** lowercase hash in the helper check in [ja_revision.py](ja_revision.py) in this separate local copy. Keep the verification in place. Never substitute an unknown binary. To use the official helper unchanged, take it from the verified release archive and confirm its hash.
5. Keep the original base paths at ZIP root. Confirm archive integrity and compare all base files with the original ZIP. Open the copy using `HongrangiPlayer.exe`. No registry, file association or desktop changes are required. See [the optional model inventory](MODELS.md) for the external runtime.

## Local tests

The first check uses temporary files and only Python's standard library. The optional arguments compare two matching UTF-8 SRT timelines. The other scripts use the Python environment described in [MODELS.md](MODELS.md). Run them from a checkout or the extracted ZIP using the corresponding interpreter.

```powershell
py -3.12 -I -B .\study\check.py
$python = "$env:LOCALAPPDATA\Teureum\study-runtime\Scripts\python.exe"
& $python -I -B .\study\check_japanese.py
& $python -I -B .\study\check_study3.py
& $python -I -B .\study\check_study4.py
```

Use an original pair of SRTs to confirm replay, hiding the translation, saving a correction and reopening it. Check both original hashes and all cue times. The offline checks do not score translation quality. Document any skipped cases in your [contribution](../CONTRIBUTING.md).
