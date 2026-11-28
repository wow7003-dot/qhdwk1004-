---
name: "youtube-longform-pipeline"
description: "유튜브 롱폼(AI 이미지+스토리텔링형) 영상을 무료 도구(yt-dlp, Whisper, HyperFrames, FFmpeg)로 자동 제작하는 파이프라인을 짜거나 실행할 때 사용."
---

# 유튜브 롱폼 자동 제작 파이프라인

주제나 링크 하나를 입력하면 대본 → 이미지 → 나레이션 → 편집 → 렌더링까지 이어지는 PC용 Python 프로그램을 만들거나 돌릴 때 이 절차를 따른다.

## 원칙
- **전부 무료.** 유료 API는 쓰지 않는다. 대본과 프롬프트 작업은 Claude·ChatGPT·Gemini 웹 무료 버전에 역할을 나눠 맡기고, 그 사이에 붙여넣을 프롬프트를 프로그램이 파일로 만들어 준다.
- **역할별 모듈.** 단계마다 스크립트를 하나씩 두고, 단계 사이에는 `work/` 폴더의 파일로만 주고받는다.
- **저작권.** yt-dlp로 받은 남의 영상은 내용 분석용으로만 쓴다. 화면, 음성, 음악을 결과물에 넣지 않는다.

## 도구와 역할
| 도구 | 역할 |
|---|---|
| yt-dlp | 참고 링크에서 오디오나 자막 받기 |
| Whisper | 음성을 텍스트·SRT로 변환하고, 내 TTS의 자막 타이밍을 뽑기 |
| Edge-TTS (무료) | 대본을 나레이션 mp3로 만들기 |
| 무료 AI 이미지 생성 (웹) | 장면별 이미지 만들기 |
| HyperFrames | HTML로 장면을 구성해 MP4로 렌더링 (Node.js 22 이상 필요) |
| FFmpeg | 배경음악 믹스, 이어 붙이기, 최종 인코딩 (HyperFrames에도 필요) |

"Emotion"이 Remotion을 뜻한다면 HyperFrames와 역할이 겹친다. 기본은 HyperFrames를 쓰고, 사용자가 원할 때만 Remotion(React)으로 바꾼다.

## 폴더 구조
```
longform/
  main.py            # 단계 순서대로 실행
  steps/
    s1_fetch.py      # yt-dlp
    s2_transcribe.py # Whisper
    s3_prompts.py    # 웹 AI용 프롬프트 생성
    s4_tts.py        # Edge-TTS
    s5_compose.py    # HyperFrames HTML 생성
    s6_render.py     # hyperframes render + FFmpeg 후처리
  work/<프로젝트명>/
    ref/ script/ images/ audio/ video/
```

## 단계

### 0. 설치 확인
`yt-dlp --version`, `ffmpeg -version`, `whisper --help`, `node -v` (22 이상), `edge-tts --help`를 확인한다. 없는 도구가 있으면 설치 명령을 알려준다.

### 1. 참고 자료 받기 (링크를 입력했을 때)
```bash
yt-dlp --write-auto-subs --sub-langs "ko,en" --skip-download -o "ref/%(id)s" URL
yt-dlp -x --audio-format mp3 -o "ref/%(id)s.%(ext)s" URL   # 자막이 없을 때
```

### 2. 텍스트로 변환
```bash
whisper ref/<id>.mp3 --model small --language ko --output_format txt --output_dir ref/
```

### 3. 대본과 이미지 프롬프트 (웹 AI 역할 분담)
`s3_prompts.py`는 사용자가 복사해 붙여넣을 프롬프트 파일을 만든다.
- **Claude**: 참고 텍스트나 주제로 롱폼 대본을 쓴다. 장면 단위로 나누고 `[장면 01]`처럼 번호를 붙인다.
- **ChatGPT**: 장면마다 영어 이미지 프롬프트를 쓴다. 화풍과 캐릭터 설명은 모든 장면에서 같게 유지한다.
- **Gemini**: 사실 확인, 제목 후보, 설명란, 태그를 만든다.

결과는 `script/script.txt`, `script/image_prompts.txt`에 저장한다. 이미지는 `images/scene_01.png`처럼 장면 번호에 맞춰 저장한다.

### 4. 나레이션
```bash
edge-tts --voice ko-KR-SunHiNeural --file script/script.txt --write-media audio/narration.mp3 --write-subtitles audio/narration.vtt
```
장면별 길이가 필요하면 장면마다 mp3를 따로 만들고 ffprobe로 길이를 잰다.

### 5. HyperFrames로 장면 구성
```bash
npx hyperframes init video && cd video
```
`s5_compose.py`가 장면 목록(이미지, 시작 시각, 길이, 자막)을 읽어 `index.html`을 만든다. 각 장면 요소에는 `data-start`, `data-duration`, `data-track-index`를 넣고, 이미지에는 느린 줌·패닝(켄 번스) 애니메이션을 준다. 나레이션 오디오와 자막도 같은 타임라인에 올린다.
```bash
npx hyperframes lint
npx hyperframes preview   # 브라우저로 확인
npx hyperframes render    # MP4 출력
```

### 6. FFmpeg 후처리
배경음악 믹스 (음악 볼륨 15%):
```bash
ffmpeg -i video/out.mp4 -i audio/bgm.mp3 -filter_complex "[1:a]volume=0.15[b];[0:a][b]amix=inputs=2:duration=first" -c:v copy final.mp4
```
여러 파트 이어 붙이기:
```bash
ffmpeg -f concat -safe 0 -i list.txt -c copy final.mp4
```

## 확인
- 최종 영상 길이가 나레이션 길이와 맞는지 ffprobe로 확인한다.
- 장면 전환이 대본의 장면 구분과 맞는지, 자막이 음성과 맞는지 미리보기로 본다.
- 배경음악은 저작권 걱정이 없는 무료 음원(유튜브 오디오 보관함 등)만 쓴다.