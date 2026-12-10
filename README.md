# ZIP NEWS 점수 개편 v2 안내

기존 버튼 ‘ChatGPT로 숏츠 기획 ↗’ 유지.

- 숏츠 잠재력: 제목 기반 규칙 점수 0~40점 (실제 조회수 예측 아님)
- 최근 72시간 신규성: 최근 뉴스 기사 제목과 비교하여 0/10/25점. 기존 수집 이력도 `data/headline_history.json`에 보존.
- 실제 인게이지먼트: 원문 조회수·좋아요·댓글 수를 RSS에서 제공하지 않아 **데이터 없음 / 35점 미평가**.
- 따라서 현재 총점 상한은 **65/100점**. 점수 65를 100점인 양 환산하지 않음.
- 첫 자동 수집 실행 이후 점수 산정이 시작되며, 과거 자료가 없는 최초 실행은 신규성 판단이 제한될 수 있음.
- 동일한 주제를 다룬 기사라도 제목 표현 차이에 따라 중복 탐지가 누락되거나 잘못 묶일 수 있음.
- 신규성은 **기사 보도 이력**을 비교하며 **기존 유튜브 영상 제작 여부**를 직접 조사하지는 않음.
- 개인 ‘제작 완료’ 상태는 브라우저에 보관. 다른 브라우저·기기에서는 자동 동기화되지 않음.

## 설치 (기존 GitHub Pages 운영자는 파일 교체만)

GitHub 저장소에서 `index.html`, `scripts/fetch_news.py` 두 파일을 새 버전으로 교체하고 GitHub Actions → ZIP NEWS 자동 뉴스 업데이트 → Run workflow 실행. GitHub Pages 배포는 기존 자동 설정을 사용합니다. ZIP 파일을 그대로 올리지 말고 반드시 압축을 풀어 경로를 유지하세요.

# ZIP NEWS | 부동산 숏츠 뉴스룸

설치·Python·AI API 키 없이 브라우저에서 사용합니다. 사이트에 실리는 기사는 Google 뉴스 RSS 검색 결과에서 자동으로 가져오고, 제목에 포함된 수치/키워드로 제작 적합성 점수를 산정합니다. 기사를 복제하지 않고 제목, 언론사, 원문 링크와 발행 시간만 제공합니다.

## GitHub Pages 첫 배포 (클릭으로 설정)

1. 이 폴더 안에 있는 파일과 **`.github` 폴더까지** GitHub 저장소 `choyumi87-lgtm/zip-news`의 `main` 브랜치 최상위에 업로드합니다. ZIP 파일 자체를 올리는 것이 아니라 **압축 해제한 파일**을 업로드해야 합니다. GitHub 저장소 상단 `Add file` → `Upload files`에서 파일/폴더를 끌어 놓고 `Commit changes`를 누릅니다.
2. GitHub 저장소 `Settings` → `Pages` → `Build and deployment` → `Source`를 **GitHub Actions**로 설정합니다.
3. GitHub 저장소 `Settings` → `Actions` → `General` → `Workflow permissions`에서 필요하면 **Read and write permissions**를 선택하고 저장합니다.
4. 저장소 `Actions` 탭에서 **ZIP NEWS 자동 뉴스 업데이트** → `Run workflow`로 첫 수집을 실행합니다. Actions가 비활성화되어 있다면 활성화해야 합니다.
5. 작업이 성공하면 `https://choyumi87-lgtm.github.io/zip-news/` 주소에서 접속합니다.

위 배포 URL은 GitHub Pages를 설정한 뒤 정상 배포되어야 작동합니다. GitHub의 계정/저장소 정책에 따라 Pages 설정이 달라질 수 있습니다. 자동 갱신은 약 3시간 간격으로 예약되며 GitHub 일정 작업 지연으로 정확한 시간 보장은 없습니다.

### 사이트 주요 기능

- 뉴스 목록·검색·카테고리·언론사·기간 필터
- 유사 기사 제목 묶기(근사치, 완벽한 이슈 그룹화 아님)
- 제목의 수치·반전·지역 키워드 기반 숏츠 소재 점수(실제 조회수 예측 아님)
- 원문 기사 열기 및 ChatGPT 숏츠 기획 프롬프트 복사
- 상태(제작 예정, 제작 완료, 보류), 저장 목록: 브라우저 로컬 저장
- 내 제작 상태 백업 및 복원(JSON)

### 비용 및 개인정보

GitHub Pages 및 GitHub Actions 무료 제공 한도 내에서 운영합니다. 별도 ChatGPT API나 vidIQ 크레딧은 사용하지 않습니다. GitHub Actions의 실행 환경에 Python이 설치되지만 **본인 PC에는 Python 설치가 필요하지 않습니다**. `localStorage` 데이터는 현재 브라우저·기기 내부에 저장되며 기기 간 동기화되지 않습니다. 저장소가 Public이므로 저장소의 코드는 공개됩니다. 개인 제작 상태는 GitHub 저장소에 업로드되지 않습니다.

### 문제가 생기면

- 뉴스가 비어 있다면 Actions 작업이 완료되었는지 확인합니다.
- Pages 주소에 404가 나오면 Settings → Pages에서 Source가 GitHub Actions인지 확인하고 성공한 Actions 배포 작업이 있는지 살펴봅니다.
- 수집이 실패하면 기존 뉴스 파일을 유지하므로 이전 갱신 시각을 확인해야 합니다.
- RSS 데이터 수집 및 링크 연결은 공급자 정책·형식 변경으로 실패할 수 있으며 실시간성·포괄성을 보장하지 않습니다.
