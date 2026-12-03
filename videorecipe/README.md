# VideoRecipe AI PRO

대본 한 편을 무료 도구만으로 유튜브 롱폼 영상으로 만드는 반자동 파이프라인입니다.
모든 단계가 `scenes.json` 하나를 읽고 씁니다.

| 단계 | 담당 | 실행 |
|---|---|---|
| 자료 조사·팩트체크 | Gemini (웹) | `research/facts.md`에 정리 |
| 대본·장면 분할 | Claude (웹) | `scenes.json` 작성 |
| 이미지 | ChatGPT·Gemini (웹) | `python modules/image.py <프로젝트>` → 프롬프트 목록 → `assets/images/<id>.png` 저장 |
| 2D 그래픽·GIF | 자동 | `node modules/motion.js <프로젝트>` → `assets/charts/<id>.mp4` |
| 음성 | Edge TTS (본인 PC) | `python modules/voice.py <프로젝트>` → `assets/voice/<id>.mp3` |
| 초벌 조립 | FFmpeg | `python modules/render.py <프로젝트>` → `output/draft.mp4`, `subtitles.srt`, `chapters.txt` |
| 썸네일 3안 | 자동 | `node modules/thumbnail.js <프로젝트>` → `output/meta/thumbnail-A~C.png` |
| 제목·설명·태그 | 자동 | `meta.json` 수정 후 `python modules/publish.py <프로젝트>` → `output/meta/` |
| 마무리 편집 | CapCut | draft.mp4를 불러와 컷·효과 다듬기 |

## 처음 한 번 설치

```bash
pip install edge-tts
npm install playwright && npx playwright install chromium
# ffmpeg: Windows는 winget install ffmpeg, Mac은 brew install ffmpeg
```

## 영상 한 편 만드는 순서

```bash
P=projects/2026-12-housing
python modules/image.py $P      # 1. image_prompts.md 열고 이미지 13장 생성·저장
node modules/motion.js $P       # 2. 차트 21개 렌더링 (이미지 자리표시도 생성)
python modules/voice.py $P      # 3. 장면별 음성 34개
python modules/render.py $P     # 4. 초벌 영상 조립
node modules/thumbnail.js $P    # 5. 썸네일 3안
python modules/publish.py $P    # 6. 설명란·태그·목차 (render.py 뒤에 실행)
```

이미지나 음성이 아직 없어도 `render.py`는 자리표시 화면과 추정 길이로 초벌을 만듭니다. 소재를 채울 때마다 다시 실행하면 됩니다.

## 2D 차트 템플릿

`templates/charts/chart.html` 한 파일에 6종이 있습니다. 브라우저에서 `chart.html#{"template":"counter","from":0,"to":2400,"decimals":0,"suffix":"만 원","label":"1년 이자"}` 처럼 열면 미리볼 수 있습니다.

| template | 쓰임 | 주요 값 |
|---|---|---|
| counter | 숫자가 올라가는 카운터 | from, to, decimals, suffix, label, note |
| diverge | 반대로 움직이는 두 화살표 | left, right |
| rate_line | 기준금리 계단 차트 | until (YYYY-MM), label |
| card | 제목 + 항목 3개 카드 | heading, items |
| checklist | 행동 5가지 체크 | active (1~5, 6=전체) |
| gauge | 안전·주의·위험 게이지 | label, safe, limit |

label·heading에 "예시"가 들어가면 오른쪽 위에 "예시 계산" 배지가 자동으로 붙습니다.

폰트: Noto Sans KR (SIL Open Font License, `templates/charts/fonts/OFL-LICENSE.txt`).
