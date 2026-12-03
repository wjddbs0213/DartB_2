import os
import re
import time
import traceback
from pathlib import Path
from tkinter import Tk, filedialog
from urllib.parse import quote

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright


HOME = "https://marketbz.com/index"
SEARCH = "https://marketbz.com/업체명으로기업조회/"
DETAIL = "https://marketbz.com/companyDetail/"

# 페이지 접속 전 3초, 다음 기업 처리 전 5초 대기
PAGE_WAIT_SECONDS = 3
PAUSE_SECONDS = 5
SAVE_EVERY = 10

REP_XPATH = "./td/div[1]/div[3]/div[1]/div[3]/span"

# 사용자 제공 XPath를 검색 결과의 각 행 기준으로 변경
ADDRESS_XPATH = "./td/div[1]/div[3]/div[1]/div[4]"

BUSINESS_PATTERN = r"(?<!\d)\d{3}[-\s]?\d{2}[-\s]?\d{5}(?!\d)"


class AccessLimitedError(RuntimeError):
    pass


class SearchRequestError(RuntimeError):
    pass


def clean_text(value):
    return "" if value is None else str(value).strip()


def digits(value):
    return re.sub(r"\D", "", clean_text(value))


def normalize_company(value):
    text = clean_text(value)
    text = re.sub(
        r"\(주\)|㈜|주식회사|\(유\)|유한회사",
        "",
        text,
    )
    return re.sub(r"[\s().,]", "", text).lower()


def representative_names(value):
    text = clean_text(value)
    text = re.sub(BUSINESS_PATTERN, "", text)
    text = re.sub(r"대표자(?:명)?\s*[:：]?", "", text)
    text = re.sub(r"외\s*\d*\s*(?:명|인).*$", "", text)

    names = set()
    for part in re.split(r"[/,，·ㆍ;&\n]+", text):
        name = re.sub(r"[\s()\[\]:：]", "", part)
        if name:
            names.add(name)
    return names


def normalize_address(value):
    text = clean_text(value)
    text = re.sub(r"^\s*(?:본사\s*)?주소\s*[:：]\s*", "", text)

    # 시·도 명칭이 길게/짧게 쓰인 경우를 통일
    province_aliases = [
        ("서울특별시", "서울"),
        ("부산광역시", "부산"),
        ("대구광역시", "대구"),
        ("인천광역시", "인천"),
        ("광주광역시", "광주"),
        ("대전광역시", "대전"),
        ("울산광역시", "울산"),
        ("세종특별자치시", "세종"),
        ("경기도", "경기"),
        ("강원특별자치도", "강원"),
        ("강원도", "강원"),
        ("충청북도", "충북"),
        ("충청남도", "충남"),
        ("전북특별자치도", "전북"),
        ("전라북도", "전북"),
        ("전라남도", "전남"),
        ("경상북도", "경북"),
        ("경상남도", "경남"),
        ("제주특별자치도", "제주"),
        ("제주도", "제주"),
    ]

    for original, replacement in province_aliases:
        if text.startswith(original):
            text = replacement + text[len(original):]
            break

    # 숫자·하이픈·건물명 등은 유지하고 공백만 제거
    return re.sub(r"\s+", "", text).lower()


def format_business_number(value):
    number = digits(value)
    if len(number) == 10:
        return f"{number[:3]}-{number[3:5]}-{number[5:]}"
    return ""


def format_phone(value):
    text = clean_text(value)

    if any(word in text for word in [
        "스탠다드에서 보기",
        "로그인 후 보기",
        "구독 후 보기",
    ]):
        return ""

    pattern = (
        r"(?<!\d)"
        r"0(?:2|[3-6][1-5]|70|80|50\d)"
        r"[-\s]?\d{3,4}[-\s]?\d{4}"
        r"(?!\d)"
    )
    match = re.search(pattern, text)
    if not match:
        return ""

    number = digits(match.group())
    prefix_length = 2 if number.startswith("02") else (
        4 if number.startswith("050") else 3
    )

    return (
        f"{number[:prefix_length]}-"
        f"{number[prefix_length:-4]}-"
        f"{number[-4:]}"
    )


def save_workbook(workbook, output):
    temporary = output.with_name(output.stem + "_임시.xlsx")
    workbook.save(temporary)

    try:
        os.replace(temporary, output)
    except PermissionError as exc:
        raise RuntimeError(
            f"결과 파일이 열려 있어 저장할 수 없습니다.\n"
            f"엑셀에서 결과 파일을 닫아주세요.\n"
            f"최신 자료는 임시 파일에 저장되었습니다: {temporary}"
        ) from exc


def open_page(page, url):
    last_error = None

    for attempt in range(3):
        time.sleep(PAGE_WAIT_SECONDS)

        try:
            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000,
            )
            status = response.status if response else None

            if status in (401, 403, 429):
                raise AccessLimitedError(
                    f"접속 제한 또는 인증 오류: HTTP {status}"
                )

            if status == 400:
                raise SearchRequestError(
                    f"검색 주소가 거부되었습니다: HTTP 400 / {url}"
                )

            if status is not None and status >= 400:
                raise RuntimeError(f"사이트 응답 오류: HTTP {status}")

            body = page.locator("body").inner_text(timeout=15000)
            lowered = body.lower()

            if any(word in lowered for word in [
                "verify you are human",
                "checking your browser",
                "captcha",
            ]):
                raise AccessLimitedError(
                    "사이트의 추가 인증 화면이 나타났습니다."
                )

            return

        except (AccessLimitedError, SearchRequestError):
            raise

        except Exception as exc:
            last_error = exc
            if attempt < 2:
                delay = 30 * (attempt + 1)
                print(f"접속 실패. {delay}초 후 재시도합니다.")
                time.sleep(delay)

    raise RuntimeError(f"사이트 접속 실패: {last_error}")


def locator_text(row, xpath):
    locator = row.locator("xpath=" + xpath)
    if locator.count() == 0:
        return ""
    return locator.first.inner_text(timeout=5000).strip()


def search_company(
    page,
    company,
    excel_representative,
    excel_address,
    existing_number,
):
    open_page(page, SEARCH + quote(company, safe=""))

    page.locator("#searchList").wait_for(
        state="attached",
        timeout=20000,
    )

    expected_company = normalize_company(company)
    expected_reps = representative_names(excel_representative)
    expected_address = normalize_address(excel_address)

    candidates = {}

    for row in page.locator("#searchList > tr").all():
        links = row.locator(
            'a[href*="/companyDetail/"]'
        ).evaluate_all(
            """elements => elements.map(element => ({
                name: element.textContent.trim(),
                href: element.getAttribute("href")
            }))"""
        )

        matching_links = [
            link for link in links
            if normalize_company(link["name"]) == expected_company
        ]
        if not matching_links:
            continue

        rep_text = locator_text(row, REP_XPATH)
        address_text = locator_text(row, ADDRESS_XPATH)

        span_match = re.search(BUSINESS_PATTERN, rep_text)
        span_number = digits(span_match.group()) if span_match else ""

        for link in matching_links:
            href_match = re.search(
                r"/companyDetail/(\d{10})(?:[/?#]|$)",
                link["href"] or "",
            )
            href_number = href_match.group(1) if href_match else ""

            # 화면 번호와 링크 번호가 다르면 수집하지 않음
            if span_number and href_number and span_number != href_number:
                continue

            number = href_number or span_number
            if len(number) != 10:
                continue

            candidate = candidates.setdefault(number, {
                "number": number,
                "rep_match": False,
                "address_match": False,
                "representative": rep_text,
                "address": address_text,
            })

            candidate["rep_match"] |= bool(
                expected_reps
                and expected_reps.intersection(
                    representative_names(rep_text)
                )
            )

            candidate["address_match"] |= bool(
                expected_address
                and normalize_address(address_text) == expected_address
            )

    if not candidates:
        return "", "기업명 일치 결과 없음"

    # 1순위: 대표자명 일치
    matched = [
        candidate for candidate in candidates.values()
        if candidate["rep_match"]
    ]
    match_method = "대표자명"

    # 대표자명 일치 결과가 없을 때만 주소 비교
    if not matched:
        matched = [
            candidate for candidate in candidates.values()
            if candidate["address_match"]
        ]
        match_method = "주소"

    if not matched:
        return "", "대표자명·주소 일치 결과 없음"

    # 기존 사업자번호가 있으면 그 번호와도 일치해야 함
    existing = digits(existing_number)
    if existing:
        if len(existing) != 10:
            return "", "기존 사업자번호 형식 확인 필요"

        matched = [
            candidate for candidate in matched
            if candidate["number"] == existing
        ]

        if not matched:
            return "", "기존 사업자번호와 매칭 결과 불일치"

    if len(matched) != 1:
        print(f"  {match_method} 일치 후보 {len(matched)}개 → 건너뜀")
        for candidate in matched:
            print(
                f"    {format_business_number(candidate['number'])}"
                f" / {candidate['representative']}"
                f" / {candidate['address']}"
            )
        return "", f"{match_method} 일치 후보 여러 개"

    selected = matched[0]
    print(
        f"  {match_method} 매칭 성공:"
        f" {format_business_number(selected['number'])}"
    )
    return selected["number"], match_method


def lookup(
    page,
    company,
    representative,
    address,
    existing_number,
    existing_phone,
):
    number, match_method = search_company(
        page,
        company,
        representative,
        address,
        existing_number,
    )

    if not number:
        return "", "", match_method

    business_number = format_business_number(number)

    if clean_text(existing_phone):
        return business_number, "", f"{match_method} 매칭 완료"

    open_page(page, DETAIL + number)

    title = page.locator("h1").first.inner_text(timeout=15000)
    if normalize_company(title) != normalize_company(company):
        return "", "", "상세 페이지 기업명 불일치"

    phone_rows = page.locator("tr").filter(
        has_text="대표전화번호"
    )

    phone = ""
    if phone_rows.count():
        phone = format_phone(
            phone_rows.first.inner_text(timeout=5000)
        )

    status = (
        f"{match_method} 매칭 완료"
        if phone
        else f"{match_method} 매칭 / 연락처 미제공 또는 권한 필요"
    )
    return business_number, phone, status


def select_excel():
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    try:
        selected = filedialog.askopenfilename(
            title="수집할 엑셀 파일 선택",
            filetypes=[("Excel 파일", "*.xlsx")],
        )
    finally:
        root.destroy()

    return Path(selected) if selected else None


def main():
    source = select_excel()
    if source is None:
        print("파일 선택을 취소했습니다.")
        return

    suffix = "_대표자주소매칭결과"
    output = (
        source
        if source.stem.endswith(suffix)
        else source.with_name(source.stem + suffix + ".xlsx")
    )

    input_path = output if output.exists() else source
    print(f"읽는 파일: {input_path}")

    workbook = load_workbook(input_path)
    sheet = (
        workbook["기업정보"]
        if "기업정보" in workbook.sheetnames
        else workbook.active
    )

    headers = {
        clean_text(cell.value): cell.column
        for cell in sheet[1]
        if clean_text(cell.value)
    }

    required = [
        "기업명",
        "대표자명",
        "주소",
        "사업자번호",
        "연락처(한국본사 기준)",
    ]
    missing = [name for name in required if name not in headers]

    if missing:
        raise RuntimeError(
            "엑셀 첫 행에 다음 열 제목이 필요합니다: "
            + ", ".join(missing)
        )

    status_header = "수집상태"
    if status_header not in headers:
        status_column = sheet.max_column + 1
        sheet.cell(1, status_column, status_header)
        headers[status_header] = status_column

    def cell(row_number, header):
        return sheet.cell(row_number, headers[header])

    pending = [
        row_number
        for row_number in range(2, sheet.max_row + 1)
        if clean_text(cell(row_number, "기업명").value)
        and not (
            clean_text(cell(row_number, "사업자번호").value)
            and clean_text(
                cell(row_number, "연락처(한국본사 기준)").value
            )
        )
    ]

    if not pending:
        print("수집할 기업이 없습니다.")
        workbook.close()
        return

    print(f"수집 대상: {len(pending)}개")
    print(f"결과 파일: {output}")
    print("실행 중에는 결과 엑셀 파일을 닫아주세요.")

    error_log = output.with_name(output.stem + "_오류기록.txt")
    processed = 0

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(source.parent / "marketbz_chrome_profile"),
            channel="chrome",
            headless=False,
            viewport={"width": 1400, "height": 900},
        )

        page = context.pages[0] if context.pages else context.new_page()
        page.set_default_timeout(20000)

        try:
            open_page(page, HOME)
            input(
                "\n브라우저에서 로그인한 뒤,"
                " 이 터미널에서 Enter를 누르세요: "
            )

            for index, row_number in enumerate(pending, start=1):
                company = clean_text(cell(row_number, "기업명").value)
                representative = clean_text(
                    cell(row_number, "대표자명").value
                )
                address = clean_text(cell(row_number, "주소").value)
                existing_number = cell(row_number, "사업자번호").value
                existing_phone = cell(
                    row_number, "연락처(한국본사 기준)"
                ).value

                print(
                    f"\n[{index}/{len(pending)}]"
                    f" 엑셀 {row_number}행: {company}"
                )

                try:
                    number, phone, status = lookup(
                        page,
                        company,
                        representative,
                        address,
                        existing_number,
                        existing_phone,
                    )

                    if not clean_text(existing_number) and number:
                        cell(row_number, "사업자번호").value = number

                    if not clean_text(existing_phone) and phone:
                        cell(
                            row_number, "연락처(한국본사 기준)"
                        ).value = phone

                    cell(row_number, status_header).value = status
                    print(f"  {status}")

                except SearchRequestError as exc:
                    # HTTP 400은 해당 행을 기록하고 다음 기업으로 진행
                    cell(row_number, status_header).value = (
                        "HTTP 400 / 기업명·검색주소 확인 필요"
                    )
                    print(f"  {exc}")
                    with error_log.open("a", encoding="utf-8") as file:
                        file.write(
                            f"\n{time.strftime('%Y-%m-%d %H:%M:%S')}"
                            f" / {row_number}행 / {company}\n{exc}\n"
                        )

                except Exception:
                    # 접속 제한, 반복 타임아웃 등은 저장 후 중단
                    cell(row_number, status_header).value = (
                        "접속 또는 처리 오류 / 재실행 필요"
                    )
                    with error_log.open("a", encoding="utf-8") as file:
                        file.write(
                            f"\n{time.strftime('%Y-%m-%d %H:%M:%S')}"
                            f" / {row_number}행 / {company}\n"
                            f"{traceback.format_exc()}\n"
                        )
                    print(traceback.format_exc())
                    print("오류가 발생하여 현재 결과를 저장하고 중단합니다.")
                    break

                processed += 1

                if processed % SAVE_EVERY == 0:
                    save_workbook(workbook, output)
                    print("  중간 저장 완료")

                if index < len(pending):
                    time.sleep(PAUSE_SECONDS)

        except KeyboardInterrupt:
            print("\n사용자가 중단했습니다. 현재 결과를 저장합니다.")

        finally:
            try:
                save_workbook(workbook, output)
                print(f"\n저장 완료: {output}")
            finally:
                context.close()
                workbook.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(traceback.format_exc())