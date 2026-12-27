# 틀음 1.7.1 · 자르기 창의 기능과 시험

보던 영상에서 **Ctrl+X**를 누르면 자르기 창이 열립니다. 자세한 조작은 [사용설명서](../사용설명서.txt)에 있습니다.

| 하고 싶은 일 | 방법 |
| --- | --- |
| 화질 그대로 자르기 | **무손실**로 저장합니다. 고른 프레임에서 정확히 자르고, 자른 자리의 몇 프레임만 다시 만듭니다. |
| 다른 파일과 잇기 | **+ 파일 추가**로 넣습니다. 크기, 코덱, 프레임 속도, 소리 형식이 달라도 하나로 이어지고, 규격이 다른 쪽만 다시 만듭니다. |
| 글을 지워 영상 자르기 | **대사**에서 자막을 열거나 말소리를 받아쓴 뒤, 지울 대사를 고릅니다. |
| 번역과 화자 | 13개 언어로 옮기고, 번역만 또는 원문과 두 줄로 넣습니다. 목소리를 나눠 한 사람의 대사만 남길 수 있습니다. |
| 요약, 챕터, 명장면, 퀴즈 | **요약**에서 만듭니다. 챕터로 나누어 저장하거나 명장면만 남깁니다. |
| 덜어 내기 | **자동 찾기**가 말 없는 곳, 군말, 장면 전환, 검은 화면을 찾습니다. |
| 변환 | H.264, HEVC, AV1, 목표 용량, 배속, 방향, AI로 2배·4배 키우기, 소리만 뽑기를 지원합니다. |
| 휴대폰으로 보내기 | 저장한 파일 옆의 단추를 누르고 QR을 찍습니다. 같은 와이파이 안에서만 열리고, 판을 닫으면 연결도 닫힙니다. |

## AI 준비

받아쓰기, 화자 구분, 번역, 요약은 처음 누를 때 필요한 것만 골라 내려받습니다. 모델과 Python은 정해 둔 해시와 대조해 다르면 쓰지 않습니다. 나머지 Python 라이브러리는 버전을 정해 PyPI에서 받습니다. 받은 뒤에는 인터넷 없이 이 PC의 CPU로 처리합니다. 사용한 모델과 라이선스는 [고지](../라이선스/NOTICE.txt)에 있습니다.

## 시험한 것

Windows 11, Core i5-14600KF 한 대에서 합성 영상과 합성 음성으로 확인했습니다.

- **프레임 대조 15건**: H.264, open-GOP H.264, 10비트 HEVC, VP9, AV1, MPEG-4, TS를 임의의 프레임에서 자르고, 결과의 모든 프레임을 원본의 같은 자리와 견주었습니다.
- **이어 붙이기와 형식**: 회전 정보가 다른 파일, 소리 트랙의 순서와 언어, HDR과 SDR 섞기, 비정방 화소, 내장 자막, PCM과 FLAC, 이름이 겹치는 저장, 취소, 깨진 입력을 확인했습니다.
- **창 조작**: 구간 고르기, 되돌리기, 대사로 자르기, 화자별로 남기기, 번역, 챕터 나누기, 작업 저장과 다시 열기, QR 전송의 이어받기와 닫힘을 실제 창에서 눌러 확인했습니다.
- **AI 준비**: 빈 폴더에 실행 환경을 새로 설치하고, 중간에 끊긴 파일을 이어받아 받아쓰기, 화자 구분, 번역까지 돌렸습니다. 요약은 영어와 한국어 대본으로 실제 모델을 돌렸고, 2분 남짓한 영상 하나에 CPU로 약 2분이 걸렸습니다.

## 알아 둘 점

- MPEG-2, 인터레이스 영상은 이어진 규격을 맞추기 위해 다시 만들어질 수 있습니다. 저장 목록에 원본 그대로 옮긴 비율이 나옵니다.
- 번역과 요약은 기계가 만든 글입니다. 시험에서도 "구 년"을 "2년"으로 적거나 새 이름을 잘못 옮긴 일이 있었습니다. 이름과 숫자는 원본 소리와 견주어 보세요. 대사와 번역은 **F2**로 고칠 수 있습니다. 화자 구분은 말이 겹치거나 한마디가 1초보다 짧으면 틀릴 수 있습니다.
- 그래픽카드로 변환하기와 AI로 2배·4배 키우기는 아직 이 시험에 들어 있지 않습니다. AI로 키우기에는 Vulkan을 지원하는 그래픽카드가 필요합니다. 그래픽카드 변환을 쓸 수 없으면 CPU로 변환합니다.
- 휴대폰이 재생하지 못하는 형식(MKV 등)은 MP4로 저장한 뒤 보내세요.

## English

Press **Ctrl+X** in the player to cut, join, convert or caption a local video. Lossless export is frame accurate and re-encodes only the frames around each cut. Transcription, speaker labels, translation and summaries run on the local CPU after a one-time download that you choose. Models and the Python package are checked against pinned hashes. The remaining Python libraries are installed from PyPI at pinned versions. The tests above used synthetic media on one Windows 11 PC. Machine-written text can be wrong, so check names and numbers against the audio.
