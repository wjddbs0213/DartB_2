import io
import os
import re
import time
import zipfile
import requests
import openpyxl
import xml.etree.ElementTree as ET
from pathlib import Path


# ==========================================================
# 설정
# ==========================================================


INPUT_FILE = "조사.xlsx"
OUTPUT_FILE = "조사_매출액완료.xlsx"

YEARS = [2024, 2025]

# 사업보고서
REPORT_CODE = "11011"

# API 호출 간 간격
REQUEST_DELAY = 0.12


# ==========================================================
# 회사명 정리
# ==========================================================

def normalize_company_name(name):
    """
    엑셀 업체명과 DART 회사명을 비교하기 위해
    공백, (주), 주식회사 등의 차이를 최대한 제거
    """

    if not name:
        return ""

    name = str(name).strip()

    name = re.sub(r"\s+", "", name)

    replace_words = [
        "(주)",
        "㈜",
        "주식회사",
        "(유)",
        "유한회사",
        "(재)",
        "재단법인",
        "(사)",
        "사단법인",
    ]

    for word in replace_words:
        name = name.replace(word, "")

    return name.lower()


# ==========================================================
# DART 기업 고유번호 전체 다운로드
# ==========================================================

def get_corp_codes(api_key):

    url = "https://opendart.fss.or.kr/api/corpCode.xml"

    params = {
        "crtfc_key": api_key
    }

    print("\n[DART] 기업 고유번호 목록 다운로드 중...")

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    try:
        zip_file = zipfile.ZipFile(
            io.BytesIO(response.content)
        )
    except zipfile.BadZipFile:
        print("\n기업 고유번호 다운로드 실패")
        print("API KEY를 확인해주세요.")
        raise

    xml_name = zip_file.namelist()[0]

    xml_data = zip_file.read(xml_name)

    root = ET.fromstring(xml_data)

    corp_list = []

    for item in root.findall("list"):

        corp_name = item.findtext("corp_name")
        corp_code = item.findtext("corp_code")
        stock_code = item.findtext("stock_code")

        corp_list.append({
            "corp_name": corp_name,
            "corp_code": corp_code,
            "stock_code": stock_code,
            "normalized": normalize_company_name(corp_name)
        })

    print(
        f"[DART] 기업 {len(corp_list):,}개 불러오기 완료"
    )

    return corp_list


# ==========================================================
# 회사명 → DART 고유번호
# ==========================================================

def find_corp(company_name, corp_list):

    target = normalize_company_name(company_name)

    if not target:
        return None

    # ------------------------------------------------------
    # 1. 완전 일치
    # ------------------------------------------------------

    exact = [
        corp
        for corp in corp_list
        if corp["normalized"] == target
    ]

    if len(exact) == 1:
        return exact[0]

    # 여러 개면 상장사 우선
    if len(exact) > 1:

        listed = [
            x for x in exact
            if x["stock_code"]
        ]

        if len(listed) == 1:
            return listed[0]

        return exact[0]

    # ------------------------------------------------------
    # 2. 부분 일치
    # ------------------------------------------------------

    partial = [
        corp
        for corp in corp_list
        if target in corp["normalized"]
        or corp["normalized"] in target
    ]

    # 부분일치가 딱 하나인 경우만 자동 선택
    if len(partial) == 1:
        return partial[0]

    return None


# ==========================================================
# 숫자 변환
# ==========================================================

def parse_amount(value):

    if value is None:
        return None

    value = str(value).strip()

    if value in ("", "-", "0"):
        if value == "0":
            return 0
        return None

    value = value.replace(",", "")

    # 괄호는 음수로 처리
    if value.startswith("(") and value.endswith(")"):
        value = "-" + value[1:-1]

    try:
        return int(value)
    except ValueError:
        return None


# ==========================================================
# 매출액 계정 찾기
# ==========================================================

def find_revenue_account(items):

    """
    손익계산서/포괄손익계산서에서
    매출액 계정을 탐색
    """

    candidates = []

    for item in items:

        sj_div = item.get("sj_div", "")

        # 손익계산서 계정만
        if sj_div not in ("IS", "CIS"):
            continue

        account_nm = (
            item.get("account_nm") or ""
        ).strip()

        account_id = (
            item.get("account_id") or ""
        ).lower()

        amount = parse_amount(
            item.get("thstrm_amount")
        )

        if amount is None:
            continue

        score = 0

        # --------------------------------------------------
        # 계정 ID 기준
        # --------------------------------------------------

        if "revenue" in account_id:
            score += 100

        if "sales" in account_id:
            score += 90

        # --------------------------------------------------
        # 계정명 기준
        # --------------------------------------------------

        exact_names = [
            "매출액",
            "수익(매출액)",
            "영업수익",
            "매출",
            "수익",
        ]

        if account_nm in exact_names:
            score += 100

        elif account_nm == "매출액(수익)":
            score += 95

        elif "매출액" in account_nm:
            score += 90

        elif "영업수익" in account_nm:
            score += 85

        elif account_nm.startswith("수익"):
            score += 60

        # 매출원가 등 제외
        exclude_words = [
            "매출원가",
            "영업비용",
            "매출총이익",
            "수익비용",
        ]

        if any(
            word in account_nm
            for word in exclude_words
        ):
            continue

        if score > 0:

            candidates.append({
                "score": score,
                "amount": amount,
                "account_nm": account_nm,
                "account_id": account_id
            })

    if not candidates:
        return None

    candidates.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return candidates[0]


# ==========================================================
# 해당 회사/연도의 매출액 조회
# ==========================================================

def get_revenue(api_key, corp_code, year):

    url = (
        "https://opendart.fss.or.kr/"
        "api/fnlttSinglAcntAll.json"
    )

    # 연결 우선, 없으면 별도
    for fs_div in ["CFS", "OFS"]:

        params = {
            "crtfc_key": api_key,
            "corp_code": corp_code,
            "bsns_year": str(year),
            "reprt_code": REPORT_CODE,
            "fs_div": fs_div,
        }

        try:

            response = requests.get(
                url,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            data = response.json()

        except Exception as error:

            print(
                f"    API 오류: {type(error).__name__}"
            )

            time.sleep(1)

            continue

        status = data.get("status")

        if status == "013":
            # 데이터 없음
            continue

        if status != "000":

            print(
                f"    DART 오류 "
                f"{status}: "
                f"{data.get('message')}"
            )

            continue

        items = data.get("list", [])

        revenue = find_revenue_account(items)

        if revenue:

            return {
                "amount": revenue["amount"],
                "fs_div": fs_div,
                "account_nm": revenue["account_nm"],
            }

        time.sleep(REQUEST_DELAY)

    return None


# ==========================================================
# 백만원 변환
# ==========================================================

def to_million_won(amount):

    if amount is None:
        return None

    # 원 → 백만원
    return round(
        amount / 1_000_000
    )


# ==========================================================
# MAIN
# ==========================================================

def main():

    api_key = os.environ.get('OPEN_DART_API_KEY', '').strip()
    if not api_key:
        raise SystemExit('OPEN_DART_API_KEY 환경 변수를 설정해주세요.')

    input_path = Path(INPUT_FILE)

    if not input_path.exists():

        print(
            f"\n{INPUT_FILE} 파일을 찾을 수 없습니다."
        )

        return

    # ----------------------------------------------
    # 엑셀 불러오기
    # ----------------------------------------------

    wb = openpyxl.load_workbook(input_path)

    ws = wb.active

    print(
        f"\n엑셀 업체 수: {ws.max_row - 1}개"
    )

    # ----------------------------------------------
    # DART 기업 목록
    # ----------------------------------------------

    try:
        corp_list = get_corp_codes(api_key)
    except requests.RequestException as error:
        raise SystemExit(f'DART 기업 목록 요청 실패: {type(error).__name__}') from None

    # ----------------------------------------------
    # 추가 정보용 열
    # ----------------------------------------------

    # 기존 구조
    # A 업체명
    # B 2024년
    # C 2025년

    ws["D1"] = "DART회사명"
    ws["E1"] = "DART고유번호"
    ws["F1"] = "비고"

    # ----------------------------------------------
    # 업체 순회
    # ----------------------------------------------

    total = ws.max_row - 1

    for row in range(2, ws.max_row + 1):

        company_name = ws.cell(
            row=row,
            column=1
        ).value

        print(
            f"\n[{row - 1}/{total}] "
            f"{company_name}"
        )

        corp = find_corp(
            company_name,
            corp_list
        )

        # ------------------------------------------
        # DART 회사 매칭 실패
        # ------------------------------------------

        if corp is None:

            print(
                "  → DART 회사명 매칭 실패"
            )

            ws.cell(
                row=row,
                column=6
            ).value = "DART 회사 매칭 실패"

            wb.save(OUTPUT_FILE)

            continue

        print(
            f"  → {corp['corp_name']} "
            f"({corp['corp_code']})"
        )

        ws.cell(
            row=row,
            column=4
        ).value = corp["corp_name"]

        ws.cell(
            row=row,
            column=5
        ).value = corp["corp_code"]

        year_results = {}

        # ------------------------------------------
        # 2024 / 2025
        # ------------------------------------------

        for year in YEARS:

            print(
                f"    {year} 조회 중..."
            )

            result = get_revenue(
                api_key,
                corp["corp_code"],
                year
            )

            if result:

                million = to_million_won(
                    result["amount"]
                )

                year_results[year] = million

                fs_text = (
                    "연결"
                    if result["fs_div"] == "CFS"
                    else "별도"
                )

                print(
                    f"    → "
                    f"{result['account_nm']} / "
                    f"{million:,} 백만원 / "
                    f"{fs_text}"
                )

            else:

                year_results[year] = None

                print(
                    "    → 매출액 조회 실패"
                )

            time.sleep(REQUEST_DELAY)

        # ------------------------------------------
        # 엑셀 기록
        # ------------------------------------------

        ws.cell(
            row=row,
            column=2
        ).value = year_results.get(2024)

        ws.cell(
            row=row,
            column=3
        ).value = year_results.get(2025)

        notes = []

        if year_results.get(2024) is None:
            notes.append(
                "2024 매출 조회실패"
            )

        if year_results.get(2025) is None:
            notes.append(
                "2025 매출 조회실패"
            )

        ws.cell(
            row=row,
            column=6
        ).value = ", ".join(notes)

        # ------------------------------------------
        # 중간저장
        # ------------------------------------------

        wb.save(OUTPUT_FILE)

    # ----------------------------------------------
    # 표시 형식
    # ----------------------------------------------

    for row in range(2, ws.max_row + 1):

        ws.cell(
            row=row,
            column=2
        ).number_format = '#,##0'

        ws.cell(
            row=row,
            column=3
        ).number_format = '#,##0'

    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 35
    ws.column_dimensions["E"].width = 15
    ws.column_dimensions["F"].width = 30

    wb.save(OUTPUT_FILE)

    print("\n" + "=" * 60)
    print("완료")
    print(f"결과 파일: {OUTPUT_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()