# 🎬 VideoRecipe AI Explorer PRO MOBILE 1.0

아이폰·안드로이드에서 쓰는 **유튜브 영상 분석 앱**입니다.
설치가 필요 없는 **모바일 웹앱(PWA)** 이라 홈 화면에 아이콘으로 추가해서 일반 앱처럼 씁니다.
앱은 무료 서버(GitHub Pages)에 올라가고 휴대폰이 YouTube·Gemini에 **직접** 연결하므로 **컴퓨터를 꺼도 작동합니다.**

---

## ✨ 기능

| 탭 | 기능 |
|---|---|
| 🔍 **영상** | 키워드 검색 · **조회수 배율**(조회수 ÷ 구독자) · 등급(🔥대박 10x+ / 🚀Great 3x+ / 👍Good 1x+) · 검색 필터(기간, 쇼츠/롱폼, 길이, 최소 조회수, 최소 배율, 최대 구독자, 정렬) · 검색기록 · CSV 저장 · **AI 트렌드 분석** |
| 📺 **채널** | 채널명 / `@핸들` / 채널ID 검색 · 구독자·총조회·평균조회 정렬 · 채널 분석(최근 30개 영상 조회수 그래프, 인기 영상, 평균 배율) · **AI 채널 분석** |
| 📁 **보관함** | 영상 저장 · 메모 · 보관함 검색 · CSV · **보관함 AI 분석** |
| ⭐ **관심채널** | 관심 채널 등록 · 채널끼리 **비교표**(구독자, 평균조회, 배율, 주간 업로드) · **AI 비교 분석** |
| ⚙️ **설정** | API 키 · AI 모드 · 국가/언어 · 백업/복원 · 앱 설치 |

**AI 분석은 2가지 엔진**
- **Gemini (무료 API)** – 성공 이유, 댓글 반응, 성공 레시피, 새 영상 기획, 제목·태그 추천
- **로컬 분석 (키 없이 완전 무료)** – 휴대폰 안에서 키워드 빈도, 제목 패턴, 쇼츠/롱폼 비교, 요일별 성과, 기회 영상 TOP5, 댓글 긍정/부정 계산
- 기본값 "자동": Gemini 키가 있으면 Gemini를 쓰고, 없거나 한도를 넘으면 로컬 분석으로 자동 전환

---

## 🚀 1단계 — 무료 API 키 2개 받기 (약 10분)

### ① YouTube Data API 키 (필수, 무료)
1. 컴퓨터나 휴대폰에서 <https://console.cloud.google.com> 접속 → 구글 로그인
2. 위쪽 **프로젝트 선택** → **새 프로젝트** → 이름 `videorecipe` → 만들기
3. <https://console.cloud.google.com/apis/library/youtube.googleapis.com> 접속 → **사용(Enable)**
4. 왼쪽 메뉴 **API 및 서비스 → 사용자 인증 정보** → **+ 사용자 인증 정보 만들기 → API 키**
5. `AIza…`로 시작하는 키를 복사해 둡니다.
6. (보안 권장) 키를 눌러 **애플리케이션 제한사항 → 웹사이트** 선택 → 아래 주소 추가 → 저장
   `https://wow7003-dot.github.io/*`
   **API 제한사항 → 키 제한 → YouTube Data API v3** 만 선택

> 무료 할당량: 하루 10,000 유닛. 검색 1번 = 약 102유닛 → **하루 약 90번 검색** 가능. 채널 분석은 3~5유닛으로 매우 저렴합니다. 앱 오른쪽 위에 오늘 사용량이 표시됩니다. (한국시간 오후 4~5시경 초기화)

### ② Gemini API 키 (선택, 무료)
1. <https://aistudio.google.com/apikey> 접속 → 구글 로그인
2. **Create API key** → 복사
3. 키가 없어도 앱은 로컬 분석으로 작동합니다.

---

## 🌐 2단계 — 무료 서버에 올리기 (택 1)

### 방법 A. GitHub Pages (추천 · 이미 코드가 GitHub에 있음)
1. <https://github.com/wow7003-dot/qhdwk1004-> 접속
2. 위쪽 **Settings** → 왼쪽 **Pages**
3. **Source**: `Deploy from a branch`
4. **Branch**: `main` (또는 이 코드가 있는 브랜치 `claude/sleepy-heisenberg-ges0xb`) / 폴더 `/ (root)` → **Save**
5. 1~3분 후 아래 주소로 접속하면 앱이 열립니다.
   **`https://wow7003-dot.github.io/qhdwk1004-/videorecipe-mobile/`**

> `main`을 선택했다면 먼저 이 브랜치를 `main`에 합쳐야(Pull Request → Merge) 합니다. 바로 쓰고 싶으면 브랜치를 `claude/sleepy-heisenberg-ges0xb`로 선택하세요.

### 방법 B. Netlify Drop (GitHub 몰라도 됨, 드래그 한 번)
1. 이 저장소에서 **Code → Download ZIP** → 압축 풀기
2. <https://app.netlify.com/drop> 접속 (무료 가입)
3. `videorecipe-mobile` **폴더를 통째로** 브라우저 창에 끌어다 놓기
4. `https://○○○.netlify.app` 주소가 생기면 끝 (YouTube 키의 웹사이트 제한에 이 주소도 추가)

### 방법 C. Cloudflare Pages
<https://pages.cloud.cloudflare.com> → Create project → **Upload assets** → `videorecipe-mobile` 폴더 업로드.

---

## 📲 3단계 — 휴대폰에 설치

### 아이폰 (iPhone 17 Pro 등, iOS)
1. **Safari**로 앱 주소 열기 (크롬 X)
2. 아래쪽 **공유 버튼(□↑)** → **홈 화면에 추가**
3. "웹 앱으로 열기"가 보이면 켜 두고 → **추가**
4. 홈 화면의 **VideoRecipe** 아이콘으로 실행 (주소창 없는 전체화면 앱)

### 안드로이드 (갤럭시 등)
1. **Chrome**으로 앱 주소 열기
2. 오른쪽 위 **⋮** → **앱 설치** (또는 홈 화면에 추가)
3. 또는 앱의 **설정 탭 → 앱 설치하기** 버튼

### 처음 실행
1. **⚙️ 설정** 탭 → YouTube 키, (선택) Gemini 키 붙여넣기
2. **저장** → **키 테스트** → ✅ 확인
3. **🔍 영상** 탭에서 검색 시작!

---

## 💡 사용 팁
- **배율 3x 이상 + 구독자 10만 이하** 필터 = 작은 채널이 터트린 "기회 영상" 찾기
- 영상 카드 **🤖 AI분석** → 댓글까지 읽고 "성공 레시피"와 새 기획 5개 제안
- 경쟁 채널을 ⭐관심채널에 3~10개 모아 **전체 비교 분석**
- 보관함·관심채널은 **휴대폰 안에만** 저장됩니다. 기기 변경 전 **설정 → 백업 파일 저장**

## 🔒 보안 · 개인정보
- API 키와 데이터는 휴대폰 브라우저(localStorage)에만 저장되고, 우리 서버로 보내지 않습니다 (서버 자체가 없음).
- YouTube 키는 1단계 ⑥처럼 **웹사이트 제한**을 걸어 두면 남이 가져가도 못 씁니다.
- 앱 주소를 공유해도 키는 공유되지 않습니다 (각자 자기 키 입력).

## ❓ 문제 해결
| 증상 | 해결 |
|---|---|
| "API 키가 올바르지 않습니다" | 키를 다시 복사, YouTube Data API v3 **사용** 상태인지 확인 |
| "웹사이트 제한…등록되어 있지 않습니다" | 키 제한에 지금 쓰는 주소(`https://…github.io/*` 또는 netlify 주소) 추가 |
| "할당량을 모두 사용" | 다음날 오후 4~5시 이후 다시 사용, 또는 구글 프로젝트를 하나 더 만들어 키 추가 |
| Gemini 오류 / 429 | 무료 분당 한도 → 1분 뒤 재시도, 또는 설정에서 모델을 `gemini-2.5-flash-lite`로 |
| 업데이트가 안 보임 | 앱을 완전히 닫았다 다시 열기 |

## 🗂️ 파일 구조
```
videorecipe-mobile/
├── index.html            화면
├── css/style.css         디자인 (다크 테마, 아이폰 노치/홈바 대응)
├── js/app.js             화면 동작
├── js/youtube.js         YouTube API · 조회수 배율 계산
├── js/ai.js              Gemini + 로컬 분석
├── js/store.js           보관함·설정 저장 (기기 내)
├── js/util.js            숫자/시간 표시, CSV
├── manifest.webmanifest  홈 화면 앱 설정
├── sw.js                 오프라인 캐시
├── icons/                앱 아이콘
└── docs/AI-ROLES.md      Claude · ChatGPT · Gemini 역할 분담
```
