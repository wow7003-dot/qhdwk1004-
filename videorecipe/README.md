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
| `img/s01.png` … | 컷별 AI 이미지 (`image_prompt` + `style`) | ChatGPT / Gemini |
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

- `voice`는 `script.txt`에 `[ ]` 확인 항목이 남아 있으면 멈춘다(시험용 `--allow-placeholders`). 음성은 `--voice ko-KR-InJoonNeural`(남성)로 바꿀 수 있다.
- `voice/voice.mp3`가 있으면 컷 길이를 음성 길이에 맞춰 비례 조정하고, `voice/subs.srt`를 화면에 입힌다.
- `--preview`는 960x540 빠른 렌더(`out/preview.mp4`), 없으면 1080p(`out/final_1080p.mp4`).
