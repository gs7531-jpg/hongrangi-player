# Study 4 · 자막 도우미와 모델 준비

**이미 자막이 있다면 [바로 듣기 연습](README.md)부터 시작하세요.** 자막을 재생하고 반복하는 데는 아래 다운로드가 필요 없습니다. 저장한 한·일 자막 열기와 교정에는 [Python 경로 설정](README.md#pair)만 필요합니다.

## 설치 범위

Windows x64, CPython 3.12 기준입니다. 설치 과정에서 인터넷을 사용합니다. 자막 처리는 로컬 파일을 사용합니다. 모델과 Python은 ZIP에 들어 있지 않습니다. 이미 쓰는 환경이 있다면 먼저 보존하고, 모르는 실행 파일이나 기존 설정을 덮어쓰지 마세요.

| 하고 싶은 일 | 준비할 항목 | 모델·사전 파일 크기 |
|---|---|---|
| 영어 재생 중 자막 초안 | 기존 [setup.py](setup.py)의 `--basic` | 약 2.74 GB |
| 영어 전체 저장과 공통 모델 | 기존 `--full` | 약 4.36 GB |
| 일본어 CPU 시험 구성 | 공통 환경, 일본어 번역기·사전, ReazonSpeech, Parakeet | 공통 파일 외 약 1.36 GB |
| 번역 후보 추가 대조 | 개발 PC 전용으로 시험한 선택 구성 | 아래 CPU 시험에는 쓰지 않음 |

표의 용량은 압축 해제한 모델과 사전 기준입니다. Python 패키지, 내려받은 압축 파일과 임시 작업 공간이 더 필요합니다. **일본어는 수동 설정**입니다. 설치 자동화와 새 Windows 환경의 처음부터 끝까지의 설치는 검증하지 않았습니다.

## 공통 환경과 영어

1. 소스와 각 모델의 사용 조건을 확인한 뒤 원하는 경우에만 실행하세요. 압축을 푼 폴더에서 `py -3.12 -I .\study\setup.py --full`은 사용자별 가상 환경과 영어·공통 파일을 준비합니다. 영어 재생만 필요하면 대신 `--basic`을 선택합니다. 기존에 직접 만든 Python 경로가 있으면 이 도구가 중단될 수 있습니다. 현재 환경을 지우거나 덮어쓰지 마세요.
2. 공통 환경 위치는 `%LOCALAPPDATA%\Teureum\study-runtime`입니다. `study.json`은 같은 상위 폴더에 있습니다. 전체 저장 설정은 `full`이 true이고 `quality`가 `models\turbo-0a363e`의 실제 절대 경로입니다. 설정의 `python`은 준비한 환경의 `Scripts\pythonw.exe`입니다.
3. **F11**에서 영어 대사를 한국어로 보거나 전체 저장을 고르세요. 저장하면 영상 옆에 `Lesson.en.srt`와 `Lesson.srt`가 생깁니다. 다른 이름의 파일로 미리 연습하는 편이 좋습니다.

## 일본어 · CPU에서 확인한 구성

기존 공통 환경에 더하는 방법입니다. 자동 자막을 처음 시도하기 전에 아래 파일의 버전과 SHA-256을 확인하세요. 파일 출처와 라이선스는 마지막 표와 [구성요소 고지](README.md#source-and-licensing)를 참조하세요.

1. 플레이어를 종료하고 **사용할 가상 환경**에서 패키지 버전을 확인합니다. 시험한 버전은 `numpy 2.5.5`, `onnxruntime 1.32.0`, `tokenizers 0.23.3`, `sherpa-onnx 2.0.4`, `av 18.1.0`, `faster-whisper 1.2.1`, `ctranslate2 4.8.5`, `pykakasi 2.3.0`입니다. `setup.py`가 일부 간접 의존성의 버전까지 고정하지는 않습니다. 사용 중인 다른 프로그램의 Python은 변경하지 마세요.
2. 형태소 분석용 [fugashi-1.5.2-cp312-cp312-win_amd64.whl](https://files.pythonhosted.org/packages/d7/ce/b18879c94c6267981a65792045321a1d71b849893b40d7e8356e0b55542c/fugashi-1.5.2-cp312-cp312-win_amd64.whl)을 확인합니다. 크기는 508407바이트이고 SHA-256은 `936d710166c5b05064ec2ce0eb347fff7a0cf102c33989012fad205346943402`입니다. 해당 가상 환경의 Python과 pip로 검증한 휠을 설치합니다. 시험 PC에서는 `%LOCALAPPDATA%\Teureum\study2-lib`에 별도로 설치했습니다. 기존 파일을 덮어쓰지 마세요.
3. [UniDic lite 1.0.8](https://pypi.org/project/unidic-lite/1.0.8/)의 [unidic-lite-1.0.8.tar.gz](https://files.pythonhosted.org/packages/55/2b/8cf7514cb57d028abcef625afa847d60ff1ffbf0049c36b78faa7c35046f/unidic-lite-1.0.8.tar.gz)을 확인합니다. 크기는 47356746바이트, SHA-256은 `db9d4572d9fdd4d00a97949d4b0741ec480ee05a7e7e2e32f547500dae27b245`입니다. 압축 안의 `unidic_lite/dicdir/`에서 아래 사전 표의 여덟 파일만 찾아 해당 폴더에 복사합니다. `COPYING`도 보존합니다.
4. 아래 **일본어 추가 파일** 표의 원본 링크에서 파일을 받고 표시된 경로와 이름으로 배치합니다. 기본 폴더는 `%LOCALAPPDATA%\Teureum\models`입니다. 이름이 같은 파일이 이미 있다면 크기와 해시를 대조합니다. 일치하지 않으면 중단하고 출처를 먼저 확인합니다. PowerShell에서 `Get-FileHash -Algorithm SHA256 -LiteralPath '확인할 파일 경로'`를 사용할 수 있습니다.
5. 플레이어를 다시 실행하고 짧은 로컬 파일을 엽니다. **F11 → 일본어 → 한국어**로 원어와 번역이 함께 뜨는지 확인합니다. 정확한 일본어 원문이 있다면 **일본어 원문 → 한국어**를 먼저 사용하세요. 원래 파일을 보존하고 새 이름의 테스트 복사본에서 전체 저장을 확인하세요.

**시험 범위**　일본어 시험에서는 모델과 사전을 별도 경로에 준비하고 CPU를 사용했습니다. 영어용 `study-q4.gguf`와 GPU, 추가 대형 번역기, 별도 최적화 그래프 없이 시험했습니다. 공통 설치 도구는 영어용 모델도 내려받습니다. 일본어 시험에 사용한 Python 의존성은 이미 갖춰져 있었습니다. [검사 결과](Study-4-QA.md)

## English setup notes

Normal subtitle practice needs no downloads. Reviewing existing aligned pairs requires [a trusted CPython 3.12 x64 interpreter](README.md#pair). For the optional speech tools, the legacy `setup.py --full` prepares the shared environment and English models. It does **not** install the Japanese models. Review the packages and licenses first. Use the Windows CPython 3.12 Fugashi wheel above in the dedicated environment. Place the eight UniDic files and the additional model files at the paths below relative to `%LOCALAPPDATA%\Teureum\models`. Compare file sizes and SHA-256 values. Restart the player and try a short local clip. The CPU test used an existing Python environment, separate model paths and no additional large language models. A fresh end-to-end installation was not tested.

## 일본어 추가 파일 · Japanese model files

Paths are relative to the models folder. Links point to pinned upstream revisions. The names on disk can differ from the download names.

| 로컬 경로 / source | Bytes | SHA-256 |
|---|---:|---|
| [`ja-ko-68c1/encoder_model.onnx`](https://huggingface.co/sappho192/aihub-ja-ko-translator/resolve/68c1d2703c8f2c3c05be2da32a1559759b6b08b0/onnxq/encoder_model.onnx) | 111923966 | `576e648583182827867a24302dbbeef1aa8002bd92a6efd09e10ee6f2d273fd1` |
| [`ja-ko-68c1/decoder_model_merged.onnx`](https://huggingface.co/sappho192/aihub-ja-ko-translator/resolve/68c1d2703c8f2c3c05be2da32a1559759b6b08b0/onnxq/decoder_model_merged.onnx) | 159578955 | `89483106eccf5fc934e82dee77f198a2fc6616725da2ebf67462d31337f35a31` |
| [`ja-ko-68c1/vocab.txt`](https://huggingface.co/sappho192/aihub-ja-ko-translator/resolve/68c1d2703c8f2c3c05be2da32a1559759b6b08b0/src_tokenizer/vocab.txt) | 236001 | `e21d5c1dbce89cc21bf82a9940656214d5313035f7d567f9654aefa320cf64d5` |
| [`ja-ko-68c1/tokenizer.json`](https://huggingface.co/sappho192/aihub-ja-ko-translator/resolve/68c1d2703c8f2c3c05be2da32a1559759b6b08b0/trg_tokenizer/tokenizer.json) | 2245821 | `f59aec8f149f6c8265b7fa147b7297e97e9bcbf45a7c90d95d69876fa4cba6b1` |
| [`reazon-291488c/decoder-epoch-99-avg-1.int8.onnx`](https://huggingface.co/reazon-research/reazonspeech-k2-v2/resolve/291488c8151be24d7da4bf7af26e533fad96e407/decoder-epoch-99-avg-1.int8.onnx) | 2959337 | `8f0bff94d38797b03b762634ed03211a8e303d06cc4603cdd0cf4199d6eb1485` |
| [`reazon-291488c/encoder-epoch-99-avg-1.int8.onnx`](https://huggingface.co/reazon-research/reazonspeech-k2-v2/resolve/291488c8151be24d7da4bf7af26e533fad96e407/encoder-epoch-99-avg-1.int8.onnx) | 154670139 | `2c7bd08a8a99f9ddd0d9e458456577b1f6279214e51426f114f9eced44c54e1d` |
| [`reazon-291488c/joiner-epoch-99-avg-1.int8.onnx`](https://huggingface.co/reazon-research/reazonspeech-k2-v2/resolve/291488c8151be24d7da4bf7af26e533fad96e407/joiner-epoch-99-avg-1.int8.onnx) | 2696970 | `49cc7ea1d3d35a40a27442db5e89996da64bf0e683a903dce76e99e57a12e4de` |
| [`reazon-291488c/tokens.txt`](https://huggingface.co/reazon-research/reazonspeech-k2-v2/resolve/291488c8151be24d7da4bf7af26e533fad96e407/tokens.txt) | 45754 | `2c3ac659818a48a0c04010e0593bbc4d7c8a24a054340b01131499c05fd52def` |
| [`parakeet-4ea9783/decoder.int8.onnx`](https://huggingface.co/ktat/sherpa-onnx-nemo-parakeet-tdt_ctc-0.6b-ja-dialogue-int8/resolve/4ea97833ccd81634bdc515bca64ee1c600469ff7/decoder.int8.onnx) | 8568472 | `68cfa74088f217f964a06caef4e29c73ae8cc19959cda7439326a68a978a040a` |
| [`parakeet-4ea9783/encoder.int8.onnx`](https://huggingface.co/ktat/sherpa-onnx-nemo-parakeet-tdt_ctc-0.6b-ja-dialogue-int8/resolve/4ea97833ccd81634bdc515bca64ee1c600469ff7/encoder.int8.onnx) | 652467723 | `d72b735fc915629ac64a7a34865d8b84a8bccb64404940ebdecb1d48dc911358` |
| [`parakeet-4ea9783/joiner.int8.onnx`](https://huggingface.co/ktat/sherpa-onnx-nemo-parakeet-tdt_ctc-0.6b-ja-dialogue-int8/resolve/4ea97833ccd81634bdc515bca64ee1c600469ff7/joiner.int8.onnx) | 3057993 | `5ccafc4643b4fe667abcbc790ff91f8719d616718336765a72fcbab270ba2ac0` |
| [`parakeet-4ea9783/tokens.txt`](https://huggingface.co/ktat/sherpa-onnx-nemo-parakeet-tdt_ctc-0.6b-ja-dialogue-int8/resolve/4ea97833ccd81634bdc515bca64ee1c600469ff7/tokens.txt) | 28557 | `732f64c53909f2620c713f4106b487d92e6f54a6915b3cd3d1dbd32f9f4f392a` |

### 사전 · UniDic

| 로컬 경로 / source | Bytes | SHA-256 |
|---|---:|---|
| `ja-ko-68c1/dic/char.bin` | 262496 | `dd31396563d8924645b80fd3c9aa7b13ca089d7748f25553a1d6bc3f9b511ae8` |
| `ja-ko-68c1/dic/COPYING` | 195 | `178ffb7cbc2beadb0b87a14497e58222b484076ba7cfc8938a07ac7627fa22c4` |
| `ja-ko-68c1/dic/dicrc` | 1444 | `fcd17f35752de1417859a15e2e1f043d666da03f36dc632e8c0ed46887883a59` |
| `ja-ko-68c1/dic/matrix.bin` | 71544726 | `88fb99efe1075d9b8b40e01bb2751e4095f1612618f2490af776eb5ed39190a9` |
| `ja-ko-68c1/dic/mecabrc` | 62 | `72021ae17e5680bb4bb3b570e7e792b567e4c6758c7b17b39fbc7c8c499229b3` |
| `ja-ko-68c1/dic/sys.dic` | 187680870 | `122c4c91f026bf4b65bbe2dfd8b9f8eeb6ab56d8eb2a7287a68bca75708ba513` |
| `ja-ko-68c1/dic/unk.dic` | 5475 | `e3b92803feeb6c2712c796b905317ec192a59729d2c1e92b2728d454169541c4` |
| `ja-ko-68c1/dic/version` | 6 | `9f6271951edca02e0c8a669a79930626717b77f0443ad8a327b93a52e4194829` |

### 공통 및 영어 · Legacy setup inventory

| 로컬 경로 / source | Bytes | SHA-256 |
|---|---:|---|
| [`sense/model.int8.onnx`](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/resolve/2365baeacb507f821a0c8120fcee3d484dba7a07/model.int8.onnx) | 239233841 | `c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51` |
| [`sense/tokens.txt`](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/resolve/2365baeacb507f821a0c8120fcee3d484dba7a07/tokens.txt) | 315894 | `f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc` |
| [`turbo-0a363e/config.json`](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/config.json) | 2263 | `b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e` |
| [`turbo-0a363e/model.bin`](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/model.bin) | 1617884929 | `e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da` |
| [`turbo-0a363e/preprocessor_config.json`](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/preprocessor_config.json) | 340 | `7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711` |
| [`turbo-0a363e/tokenizer.json`](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/tokenizer.json) | 2710337 | `297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd` |
| [`turbo-0a363e/vocabulary.json`](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/vocabulary.json) | 1068114 | `c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1` |
| [`study-q4.gguf`](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf) | 2497281120 | `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597` |

### 모델 출처와 표기

- [Japanese to Korean, sappho192](https://huggingface.co/sappho192/aihub-ja-ko-translator) · MIT
- [ReazonSpeech k2 v2](https://huggingface.co/reazon-research/reazonspeech-k2-v2) · Apache 2.0
- [NVIDIA](https://huggingface.co/nvidia/parakeet-tdt_ctc-0.6b-ja) · [DeNA](https://huggingface.co/dena-ai/parakeet-tdt_ctc-0.6b-ja-dialogue) · [ktat int8](https://huggingface.co/ktat/sherpa-onnx-nemo-parakeet-tdt_ctc-0.6b-ja-dialogue-int8) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Language models, dictionaries and runtimes have separate licenses. Check the terms at each upstream link before use or redistribution. This release does not package them.
