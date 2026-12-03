# 📱 갤럭시 하나로 끝내기 (컴퓨터 없이)

준비물: 갤럭시 폰, 구글 계정, GitHub 계정(wow7003-dot) · 약 15분

> 팁: 아래 사이트들은 모바일 화면에서 메뉴가 숨겨질 수 있습니다.
> **Chrome → 오른쪽 위 ⋮ → "데스크톱 사이트" 체크**하면 PC 화면처럼 보여 따라 하기 쉽습니다.

## 1. 무료 서버 켜기 (GitHub Pages) – 최초 1번
1. Chrome에서 `https://github.com/wow7003-dot/qhdwk1004-/settings/pages` 열기 → 로그인
2. **Build and deployment → Source**: `Deploy from a branch`
3. **Branch**: `claude/sleepy-heisenberg-ges0xb` 선택, 옆 폴더는 `/ (root)` → **Save**
4. 2~3분 기다린 뒤 페이지를 새로고침 → 위쪽에 "Your site is live at …" 표시되면 성공

## 2. YouTube API 키 받기 (필수, 무료)
1. Chrome에서 `https://console.cloud.google.com` → 구글 로그인 → 약관 동의
2. 위쪽 **프로젝트 선택 → 새 프로젝트** → 이름 `videorecipe` → 만들기
3. `https://console.cloud.google.com/apis/library/youtube.googleapis.com` → **사용**
4. ☰ 메뉴 → **API 및 서비스 → 사용자 인증 정보 → + 사용자 인증 정보 만들기 → API 키**
5. 나온 `AIza…` 키 옆 **복사** 버튼 누르기 (갤럭시 클립보드에 저장됨)
6. (권장) 키 이름 눌러 **웹사이트** 제한 → `https://wow7003-dot.github.io/*` 추가 → 저장

## 3. Gemini API 키 받기 (선택, 무료)
1. Chrome에서 `https://aistudio.google.com/apikey` → **Create API key** → 복사
2. 건너뛰어도 앱은 휴대폰 안 무료 분석으로 작동합니다.

## 4. 앱 설치
1. Chrome에서 **`https://wow7003-dot.github.io/qhdwk1004-/videorecipe-mobile/`** 열기
   (설치 전에 "데스크톱 사이트" 체크는 해제)
2. **⋮ → 앱 설치** (또는 "홈 화면에 추가") → 설치
   - 삼성 인터넷이라면: 아래 **≡ → 현재 페이지 추가 → 홈 화면**
3. 홈 화면의 **VideoRecipe** 아이콘 실행

## 5. 키 넣고 시작
1. 앱 아래 **⚙️ 설정** 탭 → YouTube 키 칸 길게 눌러 **붙여넣기**
   (갤럭시 키보드의 📋 클립보드 버튼으로 이전에 복사한 Gemini 키도 꺼낼 수 있음)
2. **저장 → 키 테스트** → ✅ 두 개 확인
3. **🔍 영상** 탭에서 검색 시작!

## 안 될 때
| 증상 | 해결 |
|---|---|
| 앱 주소가 404 | 1단계 후 2~3분 더 기다리기, Branch 선택 확인 |
| "앱 설치" 메뉴가 없음 | "데스크톱 사이트" 체크 해제 후 새로고침 |
| "웹사이트 제한" 오류 | 2-6의 주소 끝에 `/*` 정확히 입력했는지 확인 |
| 키 붙여넣기가 안 됨 | 갤럭시 키보드 📋 클립보드에서 선택 |
