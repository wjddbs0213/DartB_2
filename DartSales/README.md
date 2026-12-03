# Open DART 매출액 수집

업체명 목록을 Open DART 공시의 기업 고유번호와 연결해 2024·2025년 연간 매출액을 조회하고 Excel에 기록하는 Python 자동화입니다.

## 데이터와 처리 과정

- 입력은 첫 번째 열이 업체명인 `조사.xlsx`입니다. 직접 실행할 때는 이용 권한이 있는 입력 파일을 사용하세요.
- `dart_sales.py`가 회사명을 정규화해 공시 기업 목록에서 고유번호를 찾고 연간 사업보고서의 매출 계정을 조회합니다. 연결 재무제표를 우선하고, 필요한 경우 별도 재무제표를 사용합니다.
- 출력 `조사_매출액완료.xlsx`에는 백만원 단위 매출액, DART 회사명·고유번호와 미매칭·조회 실패 사유가 포함됩니다. 출력은 동일한 이름으로 저장됩니다.

## 실행

Python, requests, openpyxl 및 본인의 Open DART 인증 키가 필요합니다. 키는 현재 셸의 `OPEN_DART_API_KEY` 환경 변수에 설정합니다. 다음 예시는 PowerShell 7 이상에서 키를 화면에 표시하지 않고 입력받습니다.

```powershell
cd DartSales
python -m pip install -r requirements.txt
$env:OPEN_DART_API_KEY = Read-Host 'Open DART API key' -MaskInput
python dart_sales.py
Remove-Item Env:OPEN_DART_API_KEY
```

## 결과 해석과 한계

기존 결과 파일에는 입력 395행 중 DART 고유번호가 기록된 행 274개, 숫자 매출액이 기록된 행은 2024년 157개와 2025년 143개가 있습니다. 저장된 결과 파일의 집계입니다.

공시 대상 밖의 기업, 동명이거나 표기가 다른 기업, 공시 계정명이 다른 사례는 누락될 수 있습니다. 조회 실패는 매출 0을 뜻하지 않습니다. 기업 매칭과 연결·별도 기준이 올바른지 원 공시로 확인한 뒤 비교하세요. [Open DART 개발가이드](https://opendart.fss.or.kr/guide/main.do)
