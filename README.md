# 연신내·구파발 지역 상점 지도

GitHub + Streamlit Community Cloud로 배포하는 교육 프로젝트입니다. 별도의 지도 서비스 API 키가 필요하지 않습니다. OpenStreetMap 바탕 지도와 Folium 마커를 사용하며, GitHub의 `map-data` 브랜치에 관리자 수정 내용을 저장합니다.

## 1. 파일 준비

ZIP의 압축을 풉니다. 다음 파일을 GitHub 저장소의 최상위 폴더에 올립니다.

- `app.py` — 사이트 코드
- `shops.json` — 지정된 상점 19개의 초기 데이터
- `requirements.txt` — 실행에 필요한 패키지 목록
- `README.md` — 이 설명서
- `.gitignore` — 비밀 설정 파일이 Git에 올라가지 않도록 방지 (선택)

폴더째 올리지 말고 위 3개 필수 파일이 저장소 최상위에 보이게 하세요.

## 2. GitHub 저장소 만들기

1. https://github.com 접속 후 계정으로 로그인합니다.
2. 오른쪽 위 + → New repository (또는 https://github.com/new).
3. Repository name에 `eunpyeong-map` 을 입력합니다.
4. Public을 선택하고 Add a README file은 체크하지 않아도 됩니다. Create repository 클릭.
5. 빈 저장소에서 uploading an existing file 링크를 누릅니다. README가 있으면 Add file → Upload files를 사용합니다.
6. 압축을 푼 파일을 끌어다 놓고 Commit changes를 클릭합니다.
7. Code 탭에서 app.py, shops.json, requirements.txt가 보이는지 확인합니다.

## 3. 데이터 저장 브랜치 만들기 (필수)

관리자 정보가 서버 재시작 때 사라지지 않도록 별도 브랜치를 사용합니다.

1. GitHub 저장소 Code 탭 왼쪽 위 `main` 브랜치 선택 버튼을 누릅니다.
2. 검색창에 `map-data`를 입력하고 `Create branch: map-data from main`을 선택합니다.
3. 새 브랜치에 shops.json이 존재하는지 확인합니다.
4. 앱 배포 브랜치는 main, 데이터 저장 브랜치는 map-data입니다. 관리자 수정 시 main을 변경하지 않으므로 앱 코드와 수정 데이터가 분리됩니다.

## 4. 저장에 필요한 GitHub 토큰 생성

1. https://github.com/settings/personal-access-tokens/new 접속합니다.
2. Token name에 `eunpyeong-map-writer`를 입력합니다.
3. Resource owner는 자신의 GitHub 계정을 선택합니다.
4. Repository access는 Only select repositories를 선택하고 방금 만든 eunpyeong-map 저장소만 선택합니다.
5. Repository permissions에서 Contents를 Read and write로 설정합니다. Metadata의 Read-only는 자동으로 설정될 수 있습니다.
6. 적절한 만료일을 설정하고 Generate token을 눌러 발급합니다.
7. 토큰을 안전한 곳에 임시 복사합니다. 타인에게 보내지 말고, GitHub 코드나 shops.json에 넣지 마세요. 토큰 만료 시 새로 발급해야 합니다.

## 5. Streamlit에 연결 및 배포

1. https://share.streamlit.io 에 접속해 GitHub 계정으로 로그인하고 필요한 저장소 연결을 승인합니다.
2. Create app → Deploy a public app from GitHub (이미 코드가 있는 경우) 선택.
3. Repository = 자신의 GitHub 사용자명/eunpyeong-map, Branch = main, Main file path = app.py.
4. App URL은 원하는 이름으로 바꿀 수 있습니다. 기존 이름과 중복되면 다른 이름을 선택합니다.
5. Advanced settings의 Secrets 입력칸에 아래 설정을 붙여넣고 예시 사용자명과 토큰을 실제 값으로 변경합니다.

```toml
ADMIN_PASSWORD = "0109"
GITHUB_REPO = "내깃허브사용자명/eunpyeong-map"
GITHUB_BRANCH = "map-data"
GITHUB_TOKEN = "발급받은_토큰"
```

6. Save → Deploy. 빌드가 완료될 때까지 기다립니다.
7. 배포 후 수정하려면 App settings → Secrets에서 위 내용을 변경할 수 있습니다.

**중요:** 비밀번호와 토큰은 Secrets에만 기록합니다. 0109는 요청에 맞춘 시연용 비밀번호입니다. 공개 배포 전에는 긴 비밀번호로 바꾸는 편이 안전합니다. 이 앱은 소규모 학교 프로젝트용이며 운영 환경에 적합한 다중 사용자 인증·전역 로그인 시도 제한은 포함하지 않습니다.

## 6. 작동 확인

- 처음 화면에서 방문자 선택 → 전체 19곳 표시.
- 음식 종류에서 한식만 선택 → 5곳 표시.
- 양식 + 디저트 → 로드리스 베이커리 표시.
- 마커 클릭 → 설명, 출구, 주소와 네이버 지도 확인 링크.
- 처음 화면으로 돌아가 관리자 선택 → 0109 입력.
- 상점 선택 → 설명 변경 → 저장.
- 다른 브라우저나 시크릿 창에서 방문자 화면 열기 → 수정된 설명 표시 확인.
- 이미 방문 중이었다면 사이드바의 공유 데이터 새로고침 또는 브라우저 새로고침.

## 7. 초기 데이터 확인 사항

분류 총 19곳: 한식 5, 중식 3, 양식 5, 일식 4, 기타 2. 빵집은 양식/디저트, 반미와 커피를 판매하는 것으로 검색된 카페는 기타/밥 및 디저트로 설정했습니다. 분류는 관리자에서 변경할 수 있습니다.

초기 조사 기준 2026-12-24. 좌표는 공개 상점/주소 데이터를 기준으로 한 것입니다. 실제 가게 입구와 차이가 날 수 있으며 지하철 출구는 안내 출구를 기록했습니다. 같은 건물이나 인접 주소를 참고한 경우 별도로 확인 필요 표시했습니다. 특히 '카페와 바네빈'은 검색 결과 '카페와 반미 빈'이라는 유사 상호와 연결되므로 동일 가게인지 확인이 필요합니다. 중화원은 불광동 동명 상점이 아닌 연신내 대조동점으로 선택했습니다. 긴자료코는 은평진관점이며 로드리스 베이커리는 불광역 인근입니다. 실제 최단 보행 출구를 각각 검증한 것은 아닙니다.

관리자 화면에서 상점별 초기 위치·출구 참고 자료를 펼쳐 볼 수 있습니다. 주소와 좌표, 출구, 설명을 직접 수정하세요.

## 문제 해결

- ModuleNotFoundError: requirements.txt가 main 브랜치 최상위에 있는지 확인합니다.
- 초기 데이터 미리보기: Streamlit Secrets의 세 가지 GITHUB 설정이 모두 있는지 확인합니다.
- HTTP 401 / 403: 토큰 유효기간, 리포지토리 접근 권한 및 Contents Read and write 확인.
- HTTP 404: GITHUB_REPO, GITHUB_BRANCH, map-data의 shops.json 존재 확인.
- 저장 충돌: 데이터 새로고침 후 다시 수정하여 저장.
- 출구나 위치가 다르다면 관리자로 수정한 뒤 저장합니다.

로컬 실행(선택): Python 설치 환경에서 `pip install -r requirements.txt` 실행 후 `streamlit run app.py`. 비밀 설정이 없다면 방문자 초기 지도를 미리 볼 수 있지만 공유 저장은 비활성화됩니다.
