# 기업 선택 기준 추천 대시보드

취업 준비자가 중요하게 보는 직장 선택 기준을 바꾸며 기업 순위와 추천 이유를 비교할 수 있는 Streamlit 앱입니다.

![직장 선택 기준별 중요도 입력 화면](assets/preference-input.png)

## 데이터와 기술

Python, pandas, Streamlit을 사용합니다. 앱은 같은 폴더의 기업별 평가 점수, Persona별 평가 점수, 기업별 Persona 구성비 CSV 세 개를 읽습니다. 평가 항목은 워라밸, 기업 문화·가치관, 성장·커리어 기회, 보상·복지, 경영진·리더십입니다.

## 분석과 화면 구성

1. 슬라이더에서 입력한 중요도를 가중치로 사용해 기업별 평균 평점을 구합니다.
2. 기업별 가중 평균의 순위를 상대 점수로 변환합니다.
3. 같은 가중치로 Persona 적합도를 구하고, 기업별 Persona 구성비로 다시 가중 평균합니다.
4. 기업 상대 적합도 60%와 Persona 구성 적합도 40%를 합산해 순위를 표시합니다.

앱에서 기업 순위, 가장 가까운 Persona, 항목별 비교와 추천 근거를 볼 수 있습니다. 추천 순위는 입력한 중요도와 포함된 기업에 따라 달라집니다.

## 실행

```powershell
cd projects/company-fit
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## 폴더 구조

| 파일 | 역할 |
| --- | --- |
| `app.py` | 입력, 점수 계산 및 결과 화면 |
| `company_rating_profiles.csv` | 기업별 평가 항목 집계 |
| `persona_profiles.csv` | Persona별 평가 항목 집계 |
| `company_persona_distribution.csv` | 기업별 Persona 구성비 |
| `requirements.txt` | Python 의존성 |

## 해석과 다음 단계

집계 CSV에는 원자료 수집 기간, 기업별 표본 수, Persona 생성 과정이 기록되어 있지 않습니다. 가중치 60:40은 코드의 설정값이며, 실제 취업 결과로 검증된 정확도는 저장소에 기록되어 있지 않습니다. 출처와 이용 범위를 확인하고 표본 수, 평가 기간, 가중치에 따른 순위 변동을 함께 제시하면 결과를 더 쉽게 해석할 수 있습니다.
