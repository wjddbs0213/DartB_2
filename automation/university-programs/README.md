# 대학별 학과 정보 처리

한국대학교육협의회 대학별 학과 정보 CSV에서 유아교육·아동·보육 관련 학과를 선별하고 검토용 Excel 목록을 만드는 Python 작업입니다.

## 데이터와 방법

`filter_programs.py`는 CSV를 UTF-8로 읽고 필요한 경우 CP949로 다시 시도합니다. 폐과와 대학원 유형을 제외한 뒤 학과명을 여섯 키워드로 검색합니다. 학교명·학과명·학교구분명·시도명·학과상태명을 남기고 중복 행을 제거한 다음 일련번호를 붙입니다.

## 실행과 파일

```powershell
cd automation/university-programs
python -m pip install -r requirements.txt
python filter_programs.py
```

| 파일 | 용도 |
| --- | --- |
| `filter_programs.py` | 필터링과 Excel 내보내기 |
| `한국대학교육협의회_대학별학과정보.csv` | 입력 학과 목록 |
| `유아교육과_최종리스트.xlsx` | 기존 결과이며 실행 시 같은 이름으로 저장 |
| `requirements.txt` | pandas, openpyxl |

## 결과 해석과 한계

저장소의 CSV로 실행하면 기존 Excel과 같은 후보 학과 313행이 생성됩니다. 키워드가 넓어 인접 전공이 포함될 수 있고, 다른 명칭을 사용하는 학과는 빠질 수 있습니다. 공식 제공 페이지에서 최신 공시와 이용 조건을 확인할 수 있습니다. 저장소에 보관된 CSV의 다운로드 시점과 정확한 배포본은 별도 기록이 필요합니다. [전국대학별학과정보표준데이터](https://www.data.go.kr/data/15107737/standard.do)
