# DartB_2 | 데이터 분석 실습과 자동화

MySQL·Excel 주차별 학습 기록과 Python으로 구현한 기업 추천 및 데이터 수집·처리 작업을 정리했습니다.

## 프로젝트와 자동화

| 작업 | 구현 내용 |
| --- | --- |
| [기업 선택 기준 추천 대시보드](projects/company-fit/README.md) | 사용자 중요도로 기업 평가와 직원 경험 Persona를 비교하는 Streamlit 앱 |
| [Open DART 매출액 수집](DartSales/README.md) | 기업명을 공시 고유번호와 연결하고 연도별 매출액을 Excel에 기록 |
| [기업 정보 수집 자동화](automation/marketbz/README.md) | 기업명 검색 결과를 대표자명·주소와 대조하고 일치 상태를 Excel에 기록 |
| [대학별 학과 정보 처리](automation/university-programs/README.md) | 대학별 학과 CSV에서 유아교육·보육 관련 학과를 선별해 Excel로 내보내기 |

## MySQL 심화

| 주차 | 학습 기록 |
| --- | --- |
| 1주차 | [MySQL 설치와 데이터베이스 기초](SQL/S_week01.md) |
| 2주차 | [SELECT와 INSERT·UPDATE·DELETE](SQL/S_week02.md) |
| 3주차 | [데이터 타입, JOIN, SQL 프로그래밍](SQL/S_week03.md) |
| 4주차 | [테이블, 제약조건과 뷰](SQL/S_week04.md) |
| 5주차 | [인덱스 구조와 실행 계획](SQL/S_week05.md) |

## Excel 데이터 분석

| 주차 | 학습 기록 |
| --- | --- |
| 1주차 | [셀 동작·오류와 표 작성 기초](EXCEL/E_week01.md) |
| 2주차 | [셀 표시 형식과 조건부 서식](EXCEL/E_week02.md) |
| 3주차 | [통합 문서 참조·보호와 인쇄](EXCEL/E_week03.md) |
| 4주차 | [데이터 정렬과 자동·고급 필터](EXCEL/E_week04.md) |
| 5주차 | [표, 피벗 테이블과 슬라이서](EXCEL/E_week05.md) |
| 6주차 | [계산·통계, 논리·참조·집계 함수](EXCEL/E_week06.md) |

## LLM 및 LangChain 학습 자료

[판다스 스튜디오의 LangChain 강의](https://github.com/pandas-studio/langchain-basic-course)는 생성형 AI 기초, LCEL, 구조화 출력, 도구 호출, Agent, RAG 데이터 파이프라인을 다룹니다. 이 저장소의 `STUDY/`는 해당 외부 강의 자료를 보관하는 영역입니다. 출처와 이용 조건은 [LICENSE](STUDY/langchain-basic-course-main/LICENSE) 및 [NOTICE](STUDY/langchain-basic-course-main/NOTICE.md)를 참고하세요.

## 도구

MySQL 심화는 『혼자 공부하는 SQL』 교재와 주차별 과제를, Excel은 각 주차의 교재 범위와 실습 과제를 따라 학습했습니다. 프로젝트별 Python 의존성과 실행 방법은 위 각 문서에 있습니다.
