import pandas as pd

try:
    # CSV 파일 불러오기 (인코딩 자동 대응)
    df = pd.read_csv('한국대학교육협의회_대학별학과정보.csv', encoding='utf-8')
except UnicodeDecodeError:
    df = pd.read_csv('한국대학교육협의회_대학별학과정보.csv', encoding='cp949')

# 1. 조건 필터링: 폐과 제외, 대학원 제외
df_clean = df[(df['학과상태명'].astype(str) != '폐과') & (~df['학교구분명'].astype(str).str.contains('대학원'))].copy()

# 2. 총 6개의 확장된 키워드 정의
keywords = ['유아교육', '아동교육', '아동보육', '유아특수', '아동', '보육']

# 3. 학과명에 키워드가 포함된 행 필터링
condition = df_clean['학과명'].astype(str).apply(lambda x: any(k in x for k in keywords))
filtered_df = df_clean[condition].copy()

# 4. 필요한 컬럼만 추출 및 정돈 (중복 제거)
result_df = filtered_df[['학교명', '학과명', '학교구분명', '시도명', '학과상태명']].drop_duplicates().reset_index(drop=True)
result_df.insert(0, 'ID', range(1, len(result_df) + 1))

# 5. 엑셀 파일로 저장
excel_filename = "유아교육과_최종리스트.xlsx"
result_df.to_excel(excel_filename, index=False)

print(f"작업 완료! 총 {len(result_df)}개의 학과가 '{excel_filename}' 파일로 저장되었습니다.")