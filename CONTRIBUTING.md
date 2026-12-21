# 틀음에 기여하기 · Contributing

한국어와 영어 모두 환영합니다. 불편한 점을 하나만 골라 [이슈](https://github.com/gs7531-jpg/hongrangi-player/issues/new/choose)로 알려 주세요. 오류가 발생한 순서와 기대한 동작을 구분해 주시면 같은 조건에서 확인하겠습니다.

## Report a problem

Search [existing issues](https://github.com/gs7531-jpg/hongrangi-player/issues) first. Add a reproduction to an existing report if it matches. Otherwise use the bug or feedback template. A useful report gives the player version, Windows version, file type, the smallest sequence that triggers the problem, and what happened instead of the expected result.

Use a made-up file name and a few original sample lines for subtitles. Keep account details, local paths, watch history, stream URLs, private media, screenshots with identifying information and complete logs out of public reports.

## Change the player

1. Fork the repository, create a branch for one change and follow the [build instructions](README.md#build). Keep the stable player separate.
2. Run [the headless test](tests/Smoke.ps1) and check [the playback scenarios](docs/QA.md). Reproduce the issue before editing. For a Lua change you can copy just your edited scripts into a disposable portable build and restart the player.
3. Test the same steps after the fix. For UI work, check a normal and narrow window. For subtitle work, cover a similar filename and an explicit end time. For performance claims, use identical input, output size and sampling points on both builds.
4. Open a pull request with the problem, change, steps, expected and actual results, and any untested cases. Include a cropped, anonymized screenshot for visible changes when possible. List any new dependencies and their licenses.

Keep changes focused. Exclude builds, generated subtitle files, caches, local configuration overrides, watch history and credentials. Preserve existing third-party notices.

## Good starting points

- Check the English guide against the actual Korean control labels.
- Try F8 with a small window or higher Windows display scaling.
- Provide a short, original SAMI example that fails to select or clear the expected language.

## Study 4 · 자막 한 줄로 시작하기

- **재현 자료**　직접 만든 짧은 문장과 시작·끝 시각을 적습니다. 두 사람이 겹쳤는지, 파일에 일본어 자막이 이미 있었는지, 재생 중 또는 전체 저장 중이었는지 알려 주세요. 원본 영상과 사적인 대사는 제외합니다.
- **A useful first test**　Write two short, original SRT cues. Show the expected Korean and mark which times, speaker changes, negations or numbers must survive. Include a case that should stay unresolved. Keep real media and transcripts private.
- **Fast check**　From a checkout, run `py -3.12 -I -B study/check.py`. This checks timing and protection against overwriting an existing file using temporary fixtures. It needs no model weights. For alignment checks you can append the paths to two simple UTF-8 SRT files with identical cue times.
- **Deeper checks**　See [Study build and tests](study/BUILD.md) and [measured results](study/Study-4-QA.md). Document the mode, machine, start point, actual versus expected result and any skipped checks. Use the same file and starting conditions for before/after comparisons. Keep your test results separate from language-quality claims.
