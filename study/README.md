# 틀음 Study 1 · 놓친 한 문장, 내 목소리로 다시

**Windows x64용 어학 연습 시험판**입니다. [의견 한 줄 남기기](https://github.com/gs7531-jpg/hongrangi-player/issues/1) · [정식판 1.6.0](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0)

### 먼저 한 문장 따라 하기

기존 설치와 다른 폴더에 휴대용 ZIP을 전부 풀고 `HongrangiPlayer.exe`를 실행하세요. 기존 플레이어 1.6.0에 연습 메뉴를 추가한 버전입니다. 실행 파일은 서명되지 않았습니다. 내려받은 ZIP의 SHA-256을 릴리스의 목록과 대조하세요.

1. 자막이 있는 로컬 영상을 열고 **Alt+S**로 원어, **Alt+D**로 한국어 자막을 선택하세요. 다른 이름의 파일은 **Alt+O**로 불러올 수 있습니다.
2. **F11 → 대사 끝에서 멈추기**를 켜세요. **Alt+P**로도 켜고 끕니다. 작은 창은 화살표나 휠로 아래 메뉴를 보세요.
3. **Alt+V**로 번역을 가리고 들리는 대로 말하세요. 멈추면 **Alt+J**로 같은 문장, **Space**로 다음 내용을 듣습니다. **Alt+R**은 한 문장을 계속 반복합니다. **F11 → 듣기 속도 전환**은 0.75배, 0.9배, 1배 순입니다.
4. **Alt+E**로 문장을 찾고 Enter로 이동합니다. 따라 말하기는 마이크를 사용하거나 발음을 채점하지 않습니다.

**자료가 없다면** Windows 영어 데스크톱 음성과 PowerShell이 있는 PC에서 아래 명령으로 직접 작성한 카페 주문 예문 6개의 연습용 WAV와 영한 자막을 만드세요. 명령은 모두 압축을 푼 플레이어 폴더 기준입니다. 스크립트 실행이 제한된 PC에서는 이미 가진 자막을 사용하세요.

```powershell
.\study\Practice.ps1
```

`study\Cafe\Cafe.wav`를 열면 영어 자막이 같은 이름으로 준비돼 있습니다. 한국어는 **Alt+O**로 `Cafe.ko.srt`를 불러온 후 언어별로 선택하세요. 기존 Cafe 폴더는 덮어쓰지 않습니다.

### 선택 기능 · 영어 또는 일본어 음성을 한국어 자막으로

기존 자막으로 연습할 때는 아래 설치가 필요 없습니다. AI를 쓰려면 Windows x64용 CPython 3.12와 인터넷 연결이 필요합니다. 두 명령 중 하나를 한 번만 실행합니다. 모델과 패키지는 사용자 폴더에 저장됩니다. 별도 API 키나 외부 번역 서비스 없이 CPU로 처리합니다.

| 목적 | 명령 | 모델 크기 / 설치 전 확보할 공간 |
|---|---|---|
| 재생 중 자동 자막 | `py -3.12 -I .\study\setup.py --basic` | 약 2.74 GB / 6 GiB |
| 자동 자막과 파일 전체 저장 | `py -3.12 -I .\study\setup.py --full` | 약 4.36 GB / 8 GiB |

설치할 때 PyPI, GitHub, Hugging Face에서 코드와 모델을 받습니다. 실패하면 연결과 저장 공간을 확인한 뒤 같은 명령을 실행하세요. SHA-256이 다른 모델은 사용하지 않으며 기존 파일도 교체하지 않습니다. 설치가 끝나면 프로그램을 다시 실행하세요.

- **F11 → 영어 또는 일본어 → 한국어**를 고르면 현재 위치 부근부터 짧게 미리 읽습니다. 켜기 직전에 재생 중이었다면 첫 구간이 준비되면 재생합니다. 일시정지 상태에서 시작했다면 Space를 누르세요. 원어와 번역이 별도 트랙으로 추가됩니다. **Alt+I**로 진행률을 확인합니다.
- **F11 → 영어 또는 일본어 전체 저장**은 처음부터 정밀 분석합니다. 영상은 일시정지되고 준비된 구간부터 자막이 나타납니다. 완료까지 현재 파일을 열어 두세요. `Lesson.mp4` 옆에 한국어 `Lesson.srt`와 `Lesson.en.srt` 또는 `Lesson.ja.srt`를 씁니다. 같은 이름의 자막이 하나라도 있으면 저장을 시작하지 않습니다. 저장 도중 오류가 나면 두 파일을 모두 확인하세요.
- **F11 → 자동 자막 종료**로 분석을 취소하고 임시 트랙을 내립니다. 멀리 이동하거나 오디오를 바꿨다면 해당 위치에서 다시 시작하세요. 닫으면 아직 저장되지 않은 작업은 끝납니다. 임시 자막과 진행 정보는 `%LOCALAPPDATA%\Teureum` 아래에 있습니다. 강제 종료 시 남을 수 있습니다.
- `study\terms.tsv`에는 여행 용어를 넣었습니다. 프로그램을 닫고 UTF-8로 저장하세요. 한 줄에 언어 코드, 원어 표현, 한글 핵심어를 탭으로 구분합니다. 언어별 200개까지, 한 구간에서 긴 표현 4개까지 반영합니다. 핵심어가 빠진 번역에는 확인 표시가 붙습니다.

### 어느 정도 믿어도 되나요?

자막은 **자동 초안**입니다. 로컬 파일의 내장 음성 한 트랙을 대상으로 합니다. 인터넷 주소, 생방송, 마이크 입력, 외장 음성, 24시간 초과 파일은 지원하지 않습니다. 처리 속도가 느리면 다음 구간에서 멈출 수 있습니다. 파일 저장 모드에서는 SenseVoice와 Whisper의 인식 결과를 비교합니다. **[청취 불명]**과 **[번역 확인 필요]**가 뜨면 원음을 다시 들어 주세요. 이름, 숫자, 시제, 작은 목소리, 짧은 답변, 긴 문장과 겹치는 대화에는 표시 없이도 오류나 누락이 생길 수 있습니다. 일본어는 특히 36자를 넘는 긴 문장 등에서 번역을 보류합니다. 자동 번역과 사람이 검수한 자막은 품질 차이가 있습니다.

Windows 11 시험 PC 한 대에서 38.47초 영어 합성 음성 12문장과 [일본어 Common Voice 시험 자료](https://huggingface.co/datasets/japanese-asr/ja_asr.common_voice_8_0) 첫 6개를 연결한 30.84초 음성을 사용했습니다. 영어 재생용 처리에서 첫 10초 분량 준비에 8.31초, 전체에 15.75초가 걸린 실행이 있었습니다. 영어 저장본은 12구간, 일본어 저장본은 6구간이었고 일본어 3구간은 번역 확인 표시가 남았습니다. 원어·한국어 파일의 시각을 대조했습니다. 표본이 작고 CPU 부하에 따라 달라집니다. 실제 영화 전체나 모든 음성 환경을 검증한 결과는 아닙니다.

### English quick start

Extract the portable ZIP to a new folder. Open a subtitled video in HongrangiPlayer.exe. **F11** opens the study menu. **Alt+P** pauses near the end of each line. Repeat with **Alt+J**, resume with **Space** and toggle the second subtitle with **Alt+V**. The interface is Korean. The optional CPU models require Python 3.12 x64. Run one of the setup commands above. Select English or Japanese audio for Korean captions. Full export pauses playback and writes Korean and source-language SRTs next to the video. These machine drafts may omit or mistranslate speech. Playback may pause for buffering. [Share one experience](https://github.com/gs7531-jpg/hongrangi-player/issues/1) without posting media, paths or private dialogue.

### Build and verify

With a source checkout, the official 1.6.0 portable ZIP and PowerShell 7.2+, run the first command. The second command checks timing and no-overwrite behavior. Give it two generated SRT paths to compare intervals.

```powershell
.\study\Build-Study.ps1 -BaseZip ..\HongrangiPlayer-1.6.0-Portable.zip -OutputZip ..\Teureum-Study-1-Portable.zip
py -3.12 -I -B .\study\check.py
```

The player remains GPL v2 or later. The ZIP includes the study scripts. Model weights and Python packages are downloaded separately and retain their own licenses. The project does not collect usage telemetry for this feature.

- Alibaba Group / FunAudioLLM [SenseVoiceSmall](https://huggingface.co/FunAudioLLM/SenseVoiceSmall) · [FunASR model license](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE) · [sherpa-onnx conversion](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17)
- OpenAI [Whisper](https://github.com/openai/whisper) · [faster-whisper](https://github.com/SYSTRAN/faster-whisper) · [large-v3-turbo conversion](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo)
- Qwen Team [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) · [Unsloth GGUF](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) · [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) · [pykakasi](https://pypi.org/project/pykakasi/)
