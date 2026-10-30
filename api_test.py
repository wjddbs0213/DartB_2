import requests
import pandas as pd
import xml.etree.ElementTree as ET

def main():
    # 발급받으신 XML 전용 일반 인증키를 있는 그대로 사용합니다.
    api_key = "WGqJfu104zhQ7aaR81gPwDaDqvSXZfse8OB1mHvDz7FOw24c57i4uBDrUNZNrvT2dRYMGhIHF%2F%2FeN0OWQgdRDg%3D%3D"
    
    # 알려주신 End Point에 한 번에 많이 가져오기 위한 설정(numOfRows=5000)을 붙여서 요청 주소를 만듭니다.
    # 만약 에러가 난다면 API 매뉴얼을 보시고 End Point 뒤에 세부 서비스명(예: /getMajorList)을 붙여주세요.
    url = f"https://apis.data.go.kr/B340014/SchoolMajorInfoService?ServiceKey={api_key}&numOfRows=5000&pageNo=1"
    
    try:
        # 공공데이터 API 서버에 데이터를 달라고 요청합니다.
        response = requests.get(url)
        
        # 가져온 데이터가 XML 포맷이므로 파이썬의 기본 도구인 ElementTree로 분석하기 쉽게 해체합니다.
        root = ET.fromstring(response.text)
        
        # 필터링할 유아교육 관련 키워드들을 준비합니다.
        target_keywords = ['유아교육', '아동교육', '아동보육', '유아특수']
        data_list = []
        
        # XML 구조에서 각각의 학과 정보를 담고 있는 'item' 태그를 모두 찾아서 반복합니다.
        for item in root.findall('.//item'):
            # 학교명과 학과명이 들어있는 태그 이름을 API 매뉴얼에 맞춰서 적어주세요.
            # 보통 'schoolName'이나 'univNm', 학과는 'majorName'이나 'mClass' 등을 많이 씁니다.
            univ_element = item.find('schoolName')
            major_element = item.find('majorName')
            
            # 두 정보가 모두 존재하는 경우에만 글자를 추출합니다.
            if univ_element is not None and major_element is not None:
                univ_name = univ_element.text
                major_name = major_element.text
                
                # 학과 이름에 우리가 찾는 단어가 하나라도 들어가 있으면 리스트에 추가합니다.
                if any(keyword in major_name for keyword in target_keywords):
                    data_list.append({
                        "ID": len(data_list) + 1,
                        "대학명": univ_name,
                        "전공(정확한 명칭)": major_name
                    })
                    
        # 리스트에 데이터가 잘 모였다면 엑셀 파일로 깔끔하게 저장합니다.
        if data_list:
            df = pd.DataFrame(data_list)
            excel_filename = "유아교육과_최종리스트.xlsx"
            df.to_excel(excel_filename, index=False)
            print(f"작업이 성공적으로 끝나서 {excel_filename} 파일이 만들어졌어요!")
        else:
            print("조건에 맞는 학과를 찾지 못했어요. XML 태그 이름을 다시 확인해 주세요.")
            # 어떤 태그들이 있는지 직접 확인하기 위해 첫 번째 아이템의 구조를 화면에 보여줍니다.
            first_item = root.find('.//item')
            if first_item is not None:
                print("\n참고하시라고 실제 데이터의 태그 구조를 보여드릴게요:")
                for child in first_item:
                    print(f"태그 이름: {child.tag}, 내용: {child.text}")
                    
    except Exception as e:
        print(f"데이터를 처리하는 중에 에러가 났어요: {e}")

if __name__ == "__main__":
    main()
