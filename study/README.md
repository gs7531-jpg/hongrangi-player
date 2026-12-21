# 틀음 Study 4 · 한 문장을 듣고, 가리고, 다시 말하기

[휴대용 시험판과 해시](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0-study.4) · [정식판 1.6.0](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0) · [일본어 자막 사용법](Study-4.md) · [검증 결과](Study-4-QA.md) · [한 줄 피드백](https://github.com/gs7531-jpg/hongrangi-player/issues/1)

**Windows 64비트용 시험판입니다.** 플레이어와 연습 메뉴는 ZIP에 들어 있습니다. 기존 자막의 재생과 반복에는 회원 가입, 마이크, AI 설치가 필요 없습니다. 아래 1단계만으로 시작할 수 있습니다.

## 1. 자막이 있는 영상으로 시작하기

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

<a id="pair"></a>

## 2. 저장된 일본어와 한국어 자막을 교정하기

영상과 같은 폴더에 `Lesson.mp4`, `Lesson.ja.srt`, `Lesson.srt`를 둡니다. 두 SRT의 대사 수와 시작·종료 시각은 1밀리초까지 같아야 합니다. 시각이 다를 때는 1단계에서 자막을 따로 선택합니다.

자막 도우미는 **Windows용 CPython 3.12 x64**를 씁니다. 이미 이 플레이어의 Python 설정이 있으면 보존합니다. 아래 3단계의 전체 모델을 준비할 계획이라면 3단계를 먼저 읽으세요. 기존 설정이 없고 교정 기능만 원할 때 다음처럼 준비합니다.

1. PowerShell에서 `py -3.12 -I -c "import sys; print(sys.executable)"`으로 본인이 설치한 Python의 위치를 확인합니다. 그 폴더에 있는 `pythonw.exe`를 사용합니다.
2. 파일 탐색기에서 `%LOCALAPPDATA%`를 열어 `Teureum` 폴더가 없으면 만듭니다. 그 안에 `study.json`이 **없을 때만** 새 UTF-8 텍스트 파일을 만듭니다. 아래 예시에서 경로는 본인의 실제 절대 경로로 바꾸고 슬래시를 씁니다. 파일 확장자가 `.json.txt`가 되지 않도록 확인하세요.

```json
{"python":"C:/Python312/pythonw.exe","full":false,"quality":null}
```

3. 플레이어를 다시 열고 **F11 → 저장한 한·일 자막 바로 보기**를 선택합니다. **Alt+U**로 대사를 고쳐 저장하면 `Lesson.mp4.틀음교정` 아래에 새 번호의 폴더가 생깁니다. 다음에는 **최신 교정본 열기**를 고릅니다. 임시 자동 자막은 먼저 내보내야 합니다.

## 3. 한국어 자막 초안 만들기 · 선택 사항

- **일본어 원문이 있으면** 원문 번역 저장을 우선 권합니다. 원문 파일과 시각을 보존하고 옆에 한국어 SRT만 새로 만듭니다. **음성만 있으면** 재생 중 미리 읽거나 **일본어 전체 저장**으로 두 SRT를 만듭니다.
- **별도 수동 설정이 필요합니다.** 기존 `setup.py`는 영어 및 공통 환경을 준비합니다. 이 명령만으로 일본어 모델이 설치되지는 않습니다. 화면의 기본 설치 안내와 함께 [파일 목록, 용량 및 검증 방법](MODELS.md)을 먼저 확인하세요.
- 이 기능은 미리 읽을 수 있는 로컬 파일용입니다. 첫 준비와 탐색 후에는 대기가 생깁니다. **Alt+I**로 진행률을 확인하세요. 저장 중에는 재생이 멈춥니다. 같은 이름의 원문이나 한국어 파일을 덮어쓰지 않습니다. **F11 → 자동 자막 종료**로 분석과 임시 자막을 종료합니다.
- [청취 불명]이나 [뜻 확인 필요]가 있는 구간은 **다음 확인 대사 듣기**로 다시 듣습니다. 표시가 없어도 틀리거나 빠질 수 있습니다. [시험 자료와 한계](Study-4-QA.md)를 확인하세요.
- 자동 자막은 컴퓨터에서 처리합니다. 설치 시에는 인터넷이 필요합니다. 임시 자막과 작업 상태는 `%LOCALAPPDATA%\Teureum` 아래에 남을 수 있습니다. 경로, 영상, 전체 로그는 공개 이슈에 올리지 마세요.

## English quick start

Extract the [unsigned preview](https://github.com/gs7531-jpg/hongrangi-player/releases/tag/v1.6.0-study.4) to a separate folder. In the Korean UI, open a local video, select both subtitle tracks (**Alt+S**, **Alt+D**) and hide the translation with **Alt+V**. Pause on each line with **Alt+P**, replay with **Alt+J** and continue with **Space**. None of this needs Python.

To review aligned SRTs, configure a trusted Windows Python 3.12 x64 interpreter as shown above. Use a new `%LOCALAPPDATA%\Teureum\study.json` only if no setup exists. Choose **저장한 한·일 자막 바로 보기** in **F11**, then **Alt+U** to edit a saved pair. New versions are stored separately. Japanese speech and translation require [manual model setup](MODELS.md). The legacy setup alone is insufficient. See [release checks and limits](Study-4-QA.md) and [source build steps](BUILD.md).

## Source and licensing

The player remains GPL v2 or later. The ZIP includes the study scripts. Model weights and Python packages must be obtained separately and retain their own licenses. The project does not collect usage telemetry for this feature.

- Alibaba Group / FunAudioLLM [SenseVoiceSmall](https://huggingface.co/FunAudioLLM/SenseVoiceSmall) · [FunASR model license](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE) · [sherpa-onnx conversion](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17)
- OpenAI [Whisper](https://github.com/openai/whisper) · [faster-whisper](https://github.com/SYSTRAN/faster-whisper) · [large-v3-turbo conversion](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo)
- Qwen Team [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) · [Unsloth GGUF](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) · [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) · [pykakasi](https://pypi.org/project/pykakasi/)


- [ReazonSpeech k2 v2](https://huggingface.co/reazon-research/reazonspeech-k2-v2) · [Japanese–Korean translator](https://huggingface.co/sappho192/aihub-ja-ko-translator) · [Fugashi](https://pypi.org/project/fugashi/) · [UniDic lite](https://pypi.org/project/unidic-lite/1.0.8/)
- [NVIDIA](https://huggingface.co/nvidia/parakeet-tdt_ctc-0.6b-ja) → [DeNA dialogue adaptation](https://huggingface.co/dena-ai/parakeet-tdt_ctc-0.6b-ja-dialogue) → [ktat int8 conversion](https://huggingface.co/ktat/sherpa-onnx-nemo-parakeet-tdt_ctc-0.6b-ja-dialogue-int8) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
