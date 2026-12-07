# VideoRecipe AI PRO — 무료 영상 파이프라인

`shots.json` 하나로 2D 그래픽 → 음성·자막 → 켄 번스 클립 → 최종 합성까지 이어 주는 스크립트다. 비용 0원(Pillow, Edge TTS, FFmpeg).

## 준비

```bash
pip install -r requirements.txt
```

FFmpeg가 PATH에 있어야 한다. 한글 폰트는 맑은 고딕(Windows)·Apple SD 고딕(macOS)·나눔/Noto(리눅스)를 자동으로 찾고, 없으면 `VR_FONT`에 폰트 경로를 지정한다.

## 프로젝트 폴더

| 경로 | 내용 | 누가 채우나 |
| --- | --- | --- |
| `shots.json` | 컷 목록, 이미지 프롬프트, 움직임, 2D 오버레이 | Claude 초안 → 사람 검수 |
| `script.txt` | 내레이션 원고 (TTS 입력) | Claude 초안 → 사람 검수 |
| `data/rate_history.json` | 기준금리 그래프 데이터 | 한국은행 ECOS에서 확인 |
| `img/s01.jpg` … | 컷별 이미지: `stock` 단계가 Pixabay에서 `stock_query`로 받음, 또는 AI 이미지(`image_prompt` + `style`)를 같은 이름으로 넣기 | 스크립트 / ChatGPT |
| `overlay/`, `clip/`, `voice/`, `out/` | 생성물 | 스크립트 |

이미지가 없는 컷은 프롬프트가 적힌 자리표시 이미지로 대신 렌더된다. 실제 이미지를 `img/sXX.png`로 넣고 다시 돌리면 교체된다.

## 실행 순서

```bash
python run.py projects/bok-rate-hike status
python run.py projects/bok-rate-hike graphics
python run.py projects/bok-rate-hike voice
python run.py projects/bok-rate-hike all --preview
python run.py projects/bok-rate-hike all
```

- `voice`는 기본으로 `script_friendly.txt`(해요체 원고)를 `friendly` 프리셋으로 읽는다. 원고에 `[ ]` 확인 항목이 남아 있으면 멈춘다(시험용 `--allow-placeholders`).
- `voice/voice.mp3`가 있으면 컷 길이를 음성 길이에 맞춰 비례 조정하고, `voice/subs.srt`를 화면에 입힌다.
- `--preview`는 960x540 빠른 렌더(`out/preview.mp4`), 없으면 1080p(`out/final_1080p.mp4`).

## 목소리를 부드럽고 친근하게

딱딱하게 들리는 원인은 대개 세 가지다. 뉴스체 원고, 쉼 없는 한 번에 읽기, 기본 속도·톤. `voice` 단계는 이렇게 처리한다.

| 처리 | 내용 |
| --- | --- |
| 원고 | `script_friendly.txt`: '~해요'체, 짧은 문장, 시청자에게 말 거는 문장 |
| 쉼 | 문단마다 따로 읽고 사이에 0.55초, `---` 구간 경계에 1.1초 쉼 |
| 속도·톤 | `friendly` 프리셋: 속도 -4%, 음높이 +3Hz |
| 후처리 | 저음 잡음 제거, 중저음 살짝 보강, 날카로운 고음 완화, 가벼운 압축, 유튜브 음량(-16 LUFS) |
| 배경음 | `audio/bgm.mp3`를 넣으면 목소리 아래에 작게 깔리고, 말할 때 더 줄어들며, 끝에서 3초 페이드아웃 |

목소리 고르기: 아래 명령은 같은 두 문장을 한국어 음성 전부 × 프리셋 3종으로 만들어 `voice/samples/`에 저장한다. 들어 보고 마음에 드는 조합으로 실행한다.

```bash
python run.py projects/bok-rate-hike voice-samples
```

```bash
python run.py projects/bok-rate-hike voice --voice ko-KR-InJoonNeural --preset calm
```

속도·음높이는 `--rate -6% --pitch +2Hz`처럼 직접 조정할 수 있다. 배경음은 Pixabay Music처럼 상업 이용이 가능한 곡만 쓴다.

## 무료 이미지(Pixabay)

`stock` 단계는 `PIXABAY_API_KEY`로 컷마다 `stock_query`를 검색해 첫 결과를 `img/sXX.jpg`로 받고, 출처를 `img/credits.json`에 남긴다. 상업 이용 가능, 출처 표기 의무 없음. 실존 인물(정치인 등)이 나온 사진은 쓰지 않는다. 마음에 안 드는 컷은 파일을 지우고 `stock_query`를 바꿔 다시 실행한다.

Gemini API의 이미지 모델은 무료 한도가 0이라(2026년 12월 확인) 유료 결제 없이는 쓸 수 없다.

## 장면을 문단에 맞추기 (`para`)

`shots.json`의 각 장면에 `"para": N`(원고 문단 번호, 1부터)을 적으면, 그 장면은 N번째 문단을 읽기 시작할 때 나옵니다.
같은 문단에 장면이 여러 개면 그 문단 시간을 `duration_sec` 비율로 나눕니다. 모든 장면에 `para`가 있어야 적용되고,
없으면 예전처럼 챕터(`---`) 단위로 맞춥니다. 문단 시작 시각은 `voice` 단계가 `project.json`에 기록합니다.

## 2D 그래픽 종류

`card` · `lower_third` · `chips` · `quote` · `chart` · `calc` · `summary` · `subscribe` 외에 15분 영상용으로 추가:

- `table` — `title`, `columns`, `rows`, `note`. 비교표(전체 화면)
- `bars` — `title`, `unit`, `items: [{label, value, text}]`, `note`. 전년 대비 막대(전체 화면)
- `flow` — `title`, `question`, `branches: [{label, items: [[상황, 추천]]}]`, `show`. 예/아니오 흐름도. `show: 1`로 왼쪽 가지만 먼저 보여 주고 다음 장면에서 `show: 2`

## 렌더 속도

`clips` 단계는 CPU 코어 수만큼 장면을 동시에 렌더합니다(`VR_JOBS`로 조정). `thumb` 단계는 썸네일과 함께 유튜브 챕터 목록 `out/chapters.txt`도 만듭니다.
