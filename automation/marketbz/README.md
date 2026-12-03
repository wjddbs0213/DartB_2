# 기업 정보 수집 자동화

기업명으로 MarketBZ의 검색 결과를 찾고, 대표자명 또는 주소로 후보를 확인해 Excel의 기업 식별 정보를 보강하는 Python 스크립트입니다.

## 데이터와 처리

`collect_company_info.py`는 파일 선택 창으로 Excel을 입력받습니다. 첫 행에 `기업명`, `대표자명`, `주소`, `사업자번호`, `연락처(한국본사 기준)` 열이 필요합니다. 대표자명 일치를 먼저 확인하고, 확인되지 않으면 주소를 비교합니다. 기존 사업자번호가 있는 행은 번호도 검증합니다. 결과는 원본과 같은 폴더의 별도 Excel 및 오류 로그에 기록하며, 이전 결과 파일이 있으면 그 파일을 이용해 이어서 처리합니다.

## 실행

Python, Tkinter, openpyxl, Playwright, 설치된 Google Chrome이 필요합니다. 스크립트가 Chrome을 열면 이용 권한이 있는 계정으로 로그인하고 터미널에서 Enter를 누릅니다. 브라우저 프로필은 입력 파일 옆의 marketbz_chrome_profile/에 저장됩니다.

```powershell
cd automation/marketbz
python -m pip install -r requirements.txt
python collect_company_info.py
```

## 결과 해석과 한계

출력의 수집 상태를 확인하고, 이름이나 주소가 유사한 결과는 직접 검토하세요. 사이트 페이지 구조, 접근 권한과 서비스 조건에 따라 수집 가능 범위가 달라집니다. 기업 연락처나 대표자 정보가 담긴 입출력 및 오류 로그는 별도로 관리하세요.
