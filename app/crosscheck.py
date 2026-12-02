# -*- coding: utf-8 -*-
"""본문 내 인용 ↔ 참고문헌 목록 대조.

문편협 기준 II-1-(1): 본문에서 인용한 문헌은 반드시 참고문헌 목록에 포함해야 하며,
참고문헌 목록은 본문에서 인용·언급한 문헌만 제시한다.
"""
import re

_YEAR = r"(?:1[89]\d{2}|20\d{2})[a-z]?|n\.d\.|발행년불명|발행년\s*미상|연도\s*미상"   # (n.d.)·(발행년불명)도 인용이다

# 괄호 인용: (홍길동, 2020), (홍길동 외, 2020; 김철수, 2021), (Smith et al., 2020, 15-17)
# 안쪽 길이는 600자까지 — 120자로 묶었을 때 열 건 넘게 이어진 복합 인용 '(김보일, 2021; … Jiao et al.,
# 1996; …)'이 통째로 빠져 그 안의 문헌이 '인용 없음'으로 나왔다(2026-12-02 실측).
_PAREN_RE = re.compile(r"\(([^()]{2,600}?(?:1[89]\d{2}|20\d{2}|n\.d\.|발행년불명|발행년\s*미상|연도\s*미상)[^()]{0,40})\)")

# 서술 인용: 홍길동(2020), 홍길동 외(2020), Smith(2020), Smith et al.(2020), Golder와 Huberman(2006)
# 연도 뒤는 닫는 괄호·쉼표·콜론이어야 한다 — '(2025년 기준)' 같은 본문 괄호가
# 서술 인용으로 오인되어 '이루어졌다(2025…'가 허위 누락으로 보고됐다(2026-09 실측)
# 이름 길이 14자까지 — '전라남도교육청(2025)'·'울산광역시교육연구정보원(2024)' 같은 기관명이
# 5자에서 잘려 '남도교육청(2025)'로 대조되던 문제(2026-09-18 편집위원회 검토본 실측)
_KO_NAME = r"[가-힣]{2,14}"
_CJK_NAME = r"[一-鿿々〆・ー]{2,14}"           # 全国学力・学習状況調査 — 가운뎃점(・) 포함 일문 기관명
_WEST_NAME = r"[A-Z][A-Za-z\-']{2,}(?:\s+(?:of|for|the|and|on|in|de|du|des|et)\s+[A-Z][A-Za-z\-']+|\s+[A-Z][A-Za-z\-']+){0,6}"
_NARR_KO = re.compile(r"(" + _KO_NAME + r")(\s*외)?\s*\(\s*(" + _YEAR + r")(?=\s*[\),:;])")
_NARR_CJK = re.compile(r"(" + _CJK_NAME + r")\s*\(\s*(" + _YEAR + r")(?=\s*[\),:;])")
_NARR_WEST = re.compile(
    r"(" + _WEST_NAME + r")(?:\s+(?:et al\.?|and|&)\s*[A-Z]?[A-Za-z\-']*|와|과)?\s*\(\s*(" + _YEAR + r")(?=\s*[\),:;])"
)

# 법령 인용 — 연도 없이 '○○법 제6조', '○○법[법률 제18298호]', '「○○법」'으로 적는다.
# 공통기준 Ⅱ-1)(1)은 본문에서 인용한 문헌을 모두 목록에 싣게 하므로 이런 법령도 목록에
# '법령명. 공포번호' 항목이 있어야 한다(2026-09-18 편집위원회 지적: 진로교육법[법률 제18298호]
# 제6조가 목록에 없음). 단순 언급('개정 학교도서관진흥법 시행 이후')은 인용으로 보지 않는다.
_LAW_NAME = r"[가-힣]{1,20}(?:법|시행령|시행규칙|조례|규칙)"
_LAW_CITE = re.compile(
    r"(?<![가-힣])(" + _LAW_NAME + r")\s*(?:"
    r"[\[(（]\s*(?:법률|대통령령|교육부령|총리령|조례)\s*제\s*\d+\s*호\s*[\])）]"   # 진로교육법[법률 제18298호]
    r"|제\s*\d+\s*조"                                                          # 학교도서관진흥법 제3조
    r")"
)
_LAW_QUOTE = re.compile(r"「\s*(" + _LAW_NAME + r")\s*」")                      # 「학교도서관진흥법」
# 괄호 인용 '(법령명, 공포번호)' — 한국문헌정보학회 편집위원회가 요구한 꼴(60(4), 2026-11-22):
# (도서관법, 법률 제21588호) / (No Child Left Behind Act of 2001, Pub. L. No. 107-110)
_WEST_LAW_NAME = r"[A-Z][A-Za-z\-']+(?:\s+[A-Za-z\-']+){0,10}?\s+Act(?:\s+of\s+\d{4})?"
_LAW_NO = (r"(?:(?:법률|대통령령|교육부령|총리령|조례)\s*제\s*\d+\s*호"
           r"|Pub\.\s*L\.\s*No\.\s*\d+[\-–]\d+|Act\s+No\.\s*\d+)")
_LAW_PAREN = re.compile(r"[(（]\s*(" + _LAW_NAME + r"|" + _WEST_LAW_NAME + r")\s*,\s*" + _LAW_NO + r"\s*[)）]")
# 법령을 연도로 인용한 것 '(Every Student Succeeds Act, 2015)' — 목록과 짝은 맞아도 꼴이 틀렸다
_LAW_YEAR_SEG = re.compile(r"^\s*(" + _LAW_NAME + r"|" + _WEST_LAW_NAME + r")\s*,\s*((?:1[89]|20)\d{2})\s*$")
LAW_YEAR_NOTE = "법령은 연도 대신 공포번호로 인용 — (법령명, 공포번호). 예: (도서관법, 법률 제21588호)"

_STOPWORDS_KO = {"그림", "부록", "제시", "발행", "개정", "조사", "연구", "분석", "결과", "이용", "적용", "기준",
                 "차이", "현황", "비교", "변화", "증가", "감소", "연수", "근속연수", "수준", "분포", "방법", "대상",
                 # 표의 주기·시점 칸 — '매년(2005)', '격년(2016)', '시작(2007)'
                 "매년", "격년", "반기", "분기", "시작", "시행", "실시", "도입", "기점", "이후", "이전", "현재"}
_STOPWORDS_WEST = {"Table", "Figure", "Appendix", "Chapter", "Section", "Vol", "No", "The", "In", "According"}
_LAW_STOP = {"방법", "기법", "문법", "어법", "화법", "헌법", "민법", "형법", "상법", "국제법"}  # 학문·일반어


def _norm_year(y: str) -> str:
    y = (y or "").strip()
    if re.fullmatch(r"n\.d\.|발행년불명|발행년\s*미상|연도\s*미상", y):
        return "n.d."
    return re.sub(r"[a-z]$", "", y)


def _norm_name(s: str) -> str:
    """이름 대조용 정규화 — 공백·가운뎃점·괄호 안 부기 제거, 소문자."""
    s = re.sub(r"\([^)]*\)", "", s or "")
    return re.sub(r"[\s·ㆍ・\-]+", "", s).lower()


def _join_ko_break(s: str) -> str:
    """인용 괄호 안에서 줄 끝에 접힌 한글 이름 '송경⏎진'을 잇는다(괄호 안 한글은 이름뿐이다)."""
    return re.sub(r"(?<=[가-힣])[ \t]*\n\s*(?=[가-힣])", "", s or "")


def _narr_ko_name(body: str, m) -> str:
    """서술 인용의 국내 저자명 — PDF 줄 끝에서 성 한 글자만 앞줄에 남은 '곽⏎동철 외(2009)'는 '곽동철'로."""
    name = m.group(1)
    pm = re.search(r"(?:^|[^가-힣])([가-힣])[ \t]*\n\s*$", body[max(0, m.start() - 4): m.start()])
    if pm and len(name) <= 3:
        return pm.group(1) + name
    return name


def extract_citations(body_text: str) -> list[dict]:
    """본문에서 (이름, 연도) 인용 후보 추출. 법령 인용은 연도 '' + law=True."""
    found: dict[tuple, dict] = {}

    def add(name: str, year: str, snippet: str, law: bool = False, co: bool = False,
            law_year: str = ""):
        # 표 칸이나 줄 끝에서 접힌 이름 'Van\nKampen'은 한 칸 띄운 이름으로
        name = re.sub(r"\s+", " ", name).strip().rstrip(",")
        if not name or name in _STOPWORDS_KO or name in _STOPWORDS_WEST:
            return
        if law_year:
            # 연도로 인용한 법령 — 목록 대조는 법령명으로 하고, 꼴만 따로 알린다
            key = (name, "law")
            if key not in found:
                found[key] = {"name": name, "year": "", "law": True, "law_year": law_year,
                              "snippet": snippet.strip()[:90]}
            return
        if re.fullmatch(r"[가-힣]+다", name):
            # '시행되었다(2025)' 같은 서술어+연도 괄호 — '다'로 끝나는 국내 저자명은
            # 사실상 없다(외국인명은 기준상 원어로 적으므로 한글 표기 충돌도 없음)
            return
        key = (name, _norm_year(year))
        if key not in found:
            found[key] = {"name": name, "year": _norm_year(year), "snippet": snippet.strip()[:90]}
            if law:
                found[key]["law"] = True
            if co:
                # 공저자 자리의 이름 '(강봉숙, 박주현, 2019)'의 박주현 — 목록 대조는 첫 저자로
                # 하므로 누락 판정엔 안 쓰고, '이 이름은 어느 해로 인용됐나'에만 쓴다
                found[key]["co"] = True
        elif not co and found[key].get("co"):
            found[key].pop("co", None)

    # 괄호 인용 — 세미콜론 구분 복합 인용 처리
    for m in _PAREN_RE.finditer(body_text):
        inner = m.group(1)
        if re.search(r"https?://|표\s*\d|그림\s*\d|Figure|Table", inner):
            continue
        prev_first = ""
        for seg in inner.split(";"):
            # PDF 줄 끝에서 접힌 한글 이름 '남⏎영준 외' — 한 낱말로 잇는다
            seg = re.sub(r"(?<=[가-힣])[ \t]*\n\s*(?=[가-힣])", "", seg)
            # 그 밖의 줄바꿈은 한 칸으로 — '(Salton &\nMcGill, 1983)'의 '&' 뒤를 못 지워 인용을 놓쳤다
            seg = re.sub(r"\s+", " ", seg).strip()
            if prev_first and re.fullmatch(r"(?:" + _YEAR + r")(?:\s*,\s*(?:" + _YEAR + r"))*", seg):
                # '(OECD, 2013; 2019)' — 이름을 줄인 같은 저자의 다른 해(2026-12-02 실측)
                for year in re.findall(_YEAR, seg):
                    add(prev_first, year, m.group(0))
                continue
            prev_first = ""
            if re.search(_LAW_NO, seg):
                continue          # '(○○법, 법률 제N호)' — 아래 법령 인용에서 센다(법령명 속 2001을 연도로 읽지 않게)
            ly = _LAW_YEAR_SEG.match(seg)
            if ly and ly.group(1) not in _LAW_STOP and len(ly.group(1)) >= 3:
                add(ly.group(1), "", m.group(0), law_year=ly.group(2))
                continue
            years = re.findall(_YEAR, seg)
            if not years:
                continue
            ym = re.search(_YEAR, seg)
            if re.match(r"[A-Z0-9]|[가-힣](?<!년)", seg[ym.end():ym.end() + 1]) or seg[: ym.start()].rstrip().endswith("-"):
                # 연구과제 번호 'NRF-2026S1A5C4021634'·'2022개정교육과정'의 숫자는 연도가 아니다
                continue
            name_part = seg[: ym.start()].strip().rstrip(",").strip()
            # 'Association of College and Research Libraries [ACRL], 2016' — 대괄호 약어는 떼고 정식 이름으로
            name_part = re.sub(r"\s*\[[^\]]{1,15}\]", "", name_part).strip()
            name_part = re.sub(r"\s*(외|et al\.?|&.*|와$|과$)\s*$", "", name_part).strip().rstrip(",")
            # 복수 저자 표기 "김영석, 이용재" → 첫 저자
            parts = [x.strip() for x in re.split(r"[,·]", name_part) if x.strip()]   # 'and'로는 안 나눈다(기관명 속 and)
            first = parts[0] if parts else ""
            if re.fullmatch(_KO_NAME + r"|" + _WEST_NAME + r"|" + _CJK_NAME, first):
                prev_first = first
                # 한 저자의 여러 해 '(全国学校図書館協議会, 2025a, 2025b)'는 해마다 인용으로 센다
                for year in years:
                    add(first, year, m.group(0))
                    for co_name in parts[1:4]:
                        if re.fullmatch(_KO_NAME + r"|" + _WEST_NAME, co_name):
                            add(co_name, year, m.group(0), co=True)

    # 서술 인용의 앞 공저자 '박주현과 변우열(2018)' — 박주현도 2018로 인용된 이름
    for m in re.finditer(r"(" + _KO_NAME + r")\s*(?:와|과|,|·)\s*(" + _KO_NAME + r")(?:\s*외)?\s*\(\s*(" + _YEAR + r")(?=\s*[\),:;])", body_text):
        if m.group(1) not in _STOPWORDS_KO and not re.fullmatch(r"[가-힣]+다", m.group(1)):
            add(m.group(1), m.group(3), m.group(0), co=True)

    # 서술 인용
    for m in _NARR_KO.finditer(body_text):
        add(_narr_ko_name(body_text, m), m.group(3), m.group(0))
    for m in _NARR_CJK.finditer(body_text):
        add(m.group(1), m.group(2), m.group(0))
    for m in _NARR_WEST.finditer(body_text):
        add(m.group(1), m.group(2), m.group(0))

    # 법령 인용(연도 없음)
    for rx in (_LAW_CITE, _LAW_QUOTE, _LAW_PAREN):
        for m in rx.finditer(body_text):
            name = m.group(1)
            if name in _LAW_STOP or len(name) < 3:
                continue
            add(name, "", m.group(0), law=True)

    return list(found.values())


# ---------------------------------------------------------------- 본문 인용의 꼴
#
# 공통기준 Ⅰ(본문 인용)과 한국문헌정보학회지 60(4) 편집위원회 메모(2026-12-02 반영):
#   3) 2인 공저의 서술 인용은 첫 저자 뒤에 '와/과' — 'IFLA & UNESCO(2022)' → 'IFLA와 UNESCO(2022)'
#   7) 같은 저자의 복합 인용은 연대순, 세미콜론 — '(Jiao & Onwuegbuzie, 1997, 1999b)' → '1997; 1999b'
#   9) 여러 저자의 복합 인용은 참고문헌 배열순(국내 가나다 → 서양 알파벳), 세미콜론
# 저자 표기: 2인은 모두, 3인 이상은 '외/et al.' — 목록이 공저인데 본문이 한 사람만 적은 '박현영(2006)'과
# 공저자 철자가 다른 '(Fornell & Laker, 1981)'은 목록과 어긋난 인용이다.

_ETAL_RE = re.compile(r"\s*(?:외|et\s+al\.?|등)\s*$")
_ORG_HINT = re.compile(r"\b(?:of|for|the|on|in|Association|Institute|Institution|Federation|Council|"
                       r"Organization|Organisation|Department|Ministry|Library|Libraries|Society|Center|Centre|"
                       r"University|Agency|Office|Board|Commission|Foundation)\b")


def _split_cited_names(name_part: str) -> tuple[list[str], bool]:
    """'Fornell & Laker' → (['Fornell', 'Laker'], False), '김영석 외' → (['김영석'], True)."""
    s = re.sub(r"(?<=[가-힣])\s+(?=[가-힣])", "", name_part) if re.search(r"[가-힣]", name_part) else name_part
    s = re.sub(r"\s+", " ", re.sub(r"\s*\[[^\]]{1,15}\]", "", s)).strip().rstrip(",").strip()
    etal = bool(_ETAL_RE.search(s))
    s = _ETAL_RE.sub("", s).strip().rstrip(",")
    if re.search(r"[가-힣]", s):
        parts = re.split(r"\s*,\s*|\s*·\s*|(?<=[가-힣])(?:와|과)\s+", s)
    elif _ORG_HINT.search(s):
        parts = re.split(r"\s*&\s*|\s*;\s*", s)          # 기관 이름 속 and, 쉼표는 가르지 않는다
    else:
        parts = re.split(r"\s*,\s*&?\s*|\s*&\s*|\s+and\s+|\s*(?:와|과)\s+", s)
    return [p.strip() for p in parts if p.strip()], etal


def _cite_sort_key(name: str) -> tuple[int, str]:
    """참고문헌 배열순 비교용 — 국내(한글) → 서양(로마자) → 동양(한자, 가나), 그 안에서 가나다(알파벳)순."""
    grp = 0 if re.match(r"[가-힣]", name) else 2 if re.match(r"[一-鿿぀-ヿ]", name) else 1
    return grp, re.sub(r"[^0-9a-z가-힣一-鿿぀-ヿ]", "", name.lower())


def citation_forms(body_text: str) -> tuple[list[dict], list[dict]]:
    """본문 인용 하나하나의 저자 표기와 꼴 문제.

    반환 (forms, issues). forms = [{names, etal, year, snippet}] — 목록과 저자 수, 공저자를 대조하는 데 쓴다.
    issues = [{kind, snippet, note}] — 세미콜론, 배열순, 서술 인용의 '와/과'.
    """
    forms: list[dict] = []
    issues: list[dict] = []
    seen_issue: set[tuple[str, str]] = set()

    def issue(kind: str, snippet: str, note: str):
        k = (kind, snippet)
        if k not in seen_issue:
            seen_issue.add(k)
            issues.append({"kind": kind, "snippet": re.sub(r"\s+", " ", _join_ko_break(snippet)).strip()[:160],
                           "note": note})

    for m in _PAREN_RE.finditer(body_text):
        inner = m.group(1)
        if re.search(r"https?://|표\s*\d|그림\s*\d|Figure|Table|법률\s*제|Pub\.\s*L", inner):
            continue
        groups: list[dict] = []   # 같은 저자의 연도 이음('; 1999b')을 앞 저자에 묶은 인용 단위
        order_ok = True           # 인용이 아닌 조각이 끼면 순서 판정은 하지 않는다
        for seg in inner.split(";"):
            seg_s = re.sub(r"\s+", " ", _join_ko_break(seg)).strip()
            ym = re.search(_YEAR, seg_s)
            if not ym:
                order_ok = False
                continue
            if groups and re.fullmatch(r"(?:" + _YEAR + r")(?:\s*,\s*(?:" + _YEAR + r"))*(?:\s*,\s*\d[\d\-–]*)?", seg_s):
                groups[-1]["text"] += "; " + seg_s
                groups[-1]["years"] += re.findall(_YEAR, seg_s)
                continue
            if re.match(r"[A-Z0-9]|[가-힣](?<!년)", seg_s[ym.end():ym.end() + 1]):
                order_ok = False
                continue
            names, etal = _split_cited_names(seg_s[: ym.start()])
            if not names or not re.fullmatch(_KO_NAME + r"|" + _WEST_NAME + r"|" + _CJK_NAME, names[0]):
                order_ok = False
                continue
            years = re.findall(_YEAR, seg_s)
            if re.search(r"(?:" + _YEAR + r")\s*,\s*(?:" + _YEAR + r")", seg_s):
                fixed_seg = re.sub(r"((?:" + _YEAR + r"))\s*,\s*(?=(?:" + _YEAR + r"))", r"\1; ", seg_s)
                issue("same_author_years", seg_s,
                      f"같은 저자의 여러 문헌은 연대순으로 놓고 세미콜론(;)으로 구분 — {fixed_seg}")
            groups.append({"names": names, "etal": etal, "years": years, "text": seg_s})
            for y in years:
                forms.append({"names": names, "etal": etal, "year": _norm_year(y), "snippet": m.group(0)})
        if order_ok and len(groups) >= 2:
            keys = [_cite_sort_key(g["names"][0]) for g in groups]
            if any(a > b for a, b in zip(keys, keys[1:])):
                fixed = sorted(groups, key=lambda g: _cite_sort_key(g["names"][0]))
                issue("multi_author_order", m.group(0),
                      "여러 저자의 복합 인용은 참고문헌 배열순(국내 가나다, 서양 알파벳)으로 — "
                      + "(" + "; ".join(g["text"] for g in fixed) + ")")
        for g in groups:
            ys = [_norm_year(y) for y in g["years"]]
            if len(ys) >= 2 and ys != sorted(ys):
                issue("same_author_years", g["text"],
                      "같은 저자의 여러 문헌은 연대순(오래된 해 먼저)으로 — 예: (이제환, 2005; 2007)")

    # 서술 인용 — 국내 저자
    for m in re.finditer(r"(?<![가-힣])(" + _KO_NAME + r")\s*(?:와|과|,)\s*(" + _KO_NAME + r")(\s*외)?\s*\(\s*("
                         + _YEAR + r")(?=\s*[\),:;])", body_text):
        if m.group(1) in _STOPWORDS_KO or re.fullmatch(r"[가-힣]+다", m.group(1)):
            continue
        a = re.sub(r"(와|과)$", "", m.group(1))
        forms.append({"names": [a, m.group(2)], "etal": bool(m.group(3)), "year": _norm_year(m.group(4)),
                      "snippet": m.group(0)})
    for m in _NARR_KO.finditer(body_text):
        before = body_text[max(0, m.start() - 12): m.start()]
        if re.search(r"[가-힣]$", before) or re.search(r"[가-힣A-Za-z]\s*(?:와|과|,)\s*$", before):
            continue       # 낱말 중간이거나 '박현영과 남태우(2006)'의 뒷사람
        forms.append({"names": [_narr_ko_name(body_text, m)], "etal": bool(m.group(2)),
                      "year": _norm_year(m.group(3)), "snippet": body_text[max(0, m.start() - 15): m.end() + 1]})
    # 서술 인용 — 서양 저자(괄호 인용은 위에서 셌으므로 괄호 밖만)
    body_wo = _PAREN_RE.sub(lambda x: " " * len(x.group(0)), body_text)
    for m in re.finditer(r"(?<![A-Za-z])([A-Z][A-Za-z\-']+(?:\s+[A-Z][A-Za-z\-']+){0,3})\s*(&|and|와|과)\s*"
                         r"([A-Z][A-Za-z\-']+)\s*\(\s*(" + _YEAR + r")(?=\s*[\),:;])", body_wo):
        forms.append({"names": [m.group(1), m.group(3)], "etal": False, "year": _norm_year(m.group(4)),
                      "snippet": m.group(0)})
        if m.group(2) in ("&", "and") and re.search(r"[가-힣]", body_wo[m.end(): m.end() + 40]):
            issue("narrative_and", m.group(0),
                  f"2인 공저의 서술 인용은 첫 저자 뒤에 '와' 또는 '과' — 예: {m.group(1)}와 {m.group(3)}({m.group(4)})")
    for m in re.finditer(r"(?<![A-Za-z&]\s)(?<![A-Za-z])([A-Z][A-Za-z\-']{2,})(\s+et\s+al\.?)?\s*\(\s*(" + _YEAR
                         + r")(?=\s*[\),:;])", body_wo):
        before = body_wo[max(0, m.start() - 8): m.start()]
        if re.search(r"(?:&|and|와|과)\s*$|[A-Za-z]\s+$", before):
            continue
        if m.group(1) in _STOPWORDS_WEST:
            continue
        forms.append({"names": [m.group(1)], "etal": bool(m.group(2)), "year": _norm_year(m.group(3)),
                      "snippet": m.group(0)})
    return forms, issues


def _entry_surnames(e: dict) -> list[str]:
    """목록 항목 저자의 대조용 이름 — 서양은 성(소문자), 국내는 이름 전체."""
    out = []
    for a in e.get("authors") or []:
        a = re.sub(r"\([^)]*\)", "", a or "").strip()
        if not a:
            continue
        if e.get("lang") == "west" or not re.search(r"[가-힣一-鿿]", a):
            out.append(_norm_name(a.split(",")[0]))
        else:
            out.append(_norm_name(re.sub(r"\s*(외|편|공편|옮김|번역)\s*$", "", a)))
    return out


def _raw_multi_author(e: dict) -> bool:
    """원문의 저자 자리(첫 '(연도)' 앞)에 여러 사람이 적혔나 — 서양은 '&'나 'and', 국내는 쉼표."""
    raw = e.get("raw") or ""
    m = re.search(r"\(\s*(?:" + _YEAR + r")", raw)
    head = raw[: m.start()] if m else raw[:80]
    if re.search(r"[가-힣]", head[:6]):
        return bool(re.search(r"[가-힣]\s*[,·]\s*[가-힣]", head))
    return bool(re.search(r"\s(?:&|and)\s", head))


def author_form_mismatches(forms: list[dict], entries: list[dict]) -> list[dict]:
    """본문 인용의 저자 표기가 목록 항목과 어긋난 곳(첫 저자와 연도는 맞는데 공저자가 다름)."""
    by_first: dict[tuple[str, str], list[int]] = {}
    sur = [_entry_surnames(e) for e in entries]
    for i, e in enumerate(entries):
        if not sur[i] or e.get("type") in ("law", "standard") or _law_key(e):
            continue
        y = _year4(e) or _norm_year(e.get("year", ""))
        by_first.setdefault((sur[i][0], y), []).append(i)
    out, seen = [], set()
    for f in forms:
        names = f["names"]
        if f["etal"] or not names or len(names) > 2:
            continue
        # 이름으로 보이는 것만 — '(CIDOC CRM Special Interest Group, 이하 CIDOC CRM SIG, 2024)'의 부기는 공저자가 아니다
        if not all(re.fullmatch(_KO_NAME + r"|" + _WEST_NAME + r"|" + _CJK_NAME, n) for n in names):
            continue
        hits = by_first.get((_norm_name(names[0]), f["year"]))
        if not hits:
            continue
        label = (" & " if re.match(r"[A-Za-z]", names[0]) else ", ").join(names)
        note = ""
        # 공저인지는 구조화 결과(저자 수)와 원문 머리('&'·'and'·쉼표) 둘 다로 본다 — 'Price, D. J. de Solla'나
        # 'Tseng, S.-H.'를 구조화가 두 사람으로 가르면 단독 저작을 공저로 볼 수 있다(2026-12-02 실측)
        if len(names) == 1 and all(len(sur[i]) >= 2 and _raw_multi_author(entries[i]) for i in hits):
            n = min(len(sur[i]) for i in hits)
            note = (f"목록의 같은 해 문헌은 {n}인 공저 — 단독 저작이 목록에 없음. 공저면 인용에 공저자를 함께 적고"
                    "(2인은 모두, 3인 이상은 '외'나 'et al.'), 다른 문헌이면 목록에 추가")
        elif len(names) == 2:
            second = _norm_name(names[1])
            if not any(second in sur[i][1:] for i in hits):
                listed = "; ".join(", ".join((entries[i].get("authors") or [])[:3]) for i in hits)[:80]
                note = f"공저자가 목록과 다름(본문 {names[1]} / 목록 {listed}) — 철자 확인"
        if not note or (label, f["year"]) in seen:
            continue
        seen.add((label, f["year"]))
        out.append({"name": label, "year": f["year"], "snippet": re.sub(r"\s+", " ", f["snippet"]).strip()[:90],
                    "name_only_match": False, "note": note,
                    "candidates": [(entries[i].get("raw") or "")[:60] for i in hits[:3]]})
    return out


def _year4(e: dict) -> str:
    m = re.match(r"\d{4}", e.get("year") or "")
    return m.group(0) if m else ""


def is_conversion_pair(a: dict, b: dict) -> bool:
    """국문 문헌과 그 '국한문 참고문헌의 영문 표기'(영문 변환) 짝인지.

    학회 투고규정은 국문 참고문헌에 영문화 목록을 병기하게 하므로, 같은 문헌이
    국문·영문으로 한 번씩 나타나는 것은 중복이 아니라 규정 이행이다. DOI가 같다고
    '중복 의심'으로 몰거나, 영문 표기를 '본문에 인용 없음'으로 몰면 안 된다
    (국문 본문은 국문 표기로 인용한다. 2026-09 실측).
    """
    if "is_en_conversion" in a or "is_en_conversion" in b:
        # 원고가 소절 표제('국한문 참고문헌의 영문 표기' 등)로 변환 구역을 명시한 경우
        # extract 단계가 달아 준 플래그가 우선이다 — 변환끼리·원문끼리는 짝이 아니고,
        # 표제 밖의 서양어 문헌은 변환 표기가 아니므로 휴리스틱으로 짝짓지 않는다.
        if bool(a.get("is_en_conversion")) == bool(b.get("is_en_conversion")):
            return False
        # 표제로 확정된 변환 항목은 lang 표시와 무관하게 '영문 쪽'이다 — AI가 로마자 변환
        # 항목의 lang을 'ko'로 매기면 아래 lang 검사가 둘 다 국문으로 보고 짝을 부정해
        # 같은 DOI의 원문↔변환이 '중복 의심 11쌍'으로 보고됐다(2026-09-18 실측)
        ko, west = (a, b) if b.get("is_en_conversion") else (b, a)
    else:
        if (a.get("lang") == "west") == (b.get("lang") == "west"):
            return False  # 둘 다 국문이거나 둘 다 서양어면 변환 짝이 아니다
        ko, west = (a, b) if b.get("lang") == "west" else (b, a)
    da, db = (ko.get("doi") or "").lower(), (west.get("doi") or "").lower()
    if da and da == db:
        return True
    if _year4(ko) != _year4(west):
        return False
    if ko.get("volume") and ko.get("pages") and \
            ko.get("volume") == west.get("volume") and ko.get("issue") == west.get("issue") and \
            re.sub(r"\D", "", ko["pages"]) == re.sub(r"\D", "", west.get("pages") or ""):
        return True
    # 권·호·면수가 없는 유형(학위논문·보고서·법령·단행본)은 같은 해 같은 유형이면 짝으로 본다
    # — 잘못 짝지어도 결과는 경고 억제뿐이라, 허위 경고보다 해가 작다
    return ko.get("type") in ("thesis", "report", "law", "book") and ko.get("type") == west.get("type")


def en_conversion_flags(entries: list[dict]) -> list[bool]:
    """항목별 '영문 변환 표기' 여부.

    원고가 소절 표제('국한문 참고문헌의 영문 표기'·'영문 변환 목록' 등)를 명시해
    extract 단계에서 is_en_conversion 플래그가 달렸으면 그것을 그대로 쓴다(표제 기반이
    더 정확하고, DOI·권호면수가 없는 유형까지 빠짐없이 잡는다). 플래그가 없는 원고에서만
    서지 요소 휴리스틱(is_conversion_pair)으로 추정한다.
    """
    if any("is_en_conversion" in e for e in entries):
        return [bool(e.get("is_en_conversion")) for e in entries]
    ko_entries = [e for e in entries if e.get("lang") != "west"]
    return [e.get("lang") == "west" and any(is_conversion_pair(k, e) for k in ko_entries)
            for e in entries]


def _ref_keys(entry: dict) -> set[tuple[str, str]]:
    """참고문헌 한 건에서 매칭용 (이름, 연도) 키 집합 생성.

    연도는 앞 4자리만 쓴다 — 신문 기사 '백원근 (2024. 04. 25.)'의 연도가 '2024. 04. 25.'로
    남아 본문 (백원근, 2024)와 어긋나던 문제. 서양 기관 저자는 전체 이름과 마지막 낱말
    ('Great School Libraries' → 'libraries') 둘 다, 괄호 약칭('…Achievement(IEA)' → 'iea')도 키로.
    """
    keys = set()
    year = _year4(entry) or _norm_year(entry.get("year", ""))
    if not year and re.search(r"n\.d\.|발행년불명|미상", entry.get("raw") or ""):
        year = "n.d."
    years = {year}
    if entry.get("orig_year"):
        years.add(_norm_year(str(entry["orig_year"]))[:4])
    for a in entry.get("authors") or []:
        a = a.strip()
        if not a:
            continue
        abbr = re.findall(r"\(([A-Z][A-Za-z]{1,10})\)", a)
        if entry.get("lang") == "west":
            last = re.sub(r"\([^)]*\)", "", a.split(",")[0]).strip()
            names = {last.lower()}
            if " " in last:
                names.add(last.split()[-1].lower())
            names.update(x.lower() for x in abbr)
            for y in years:
                for n in names:
                    keys.add((n, y))
        else:
            name = re.sub(r"\s*(외|편|공편|옮김|번역)\s*$", "", a).strip()
            for y in years:
                keys.add((name, y))
                for x in abbr:
                    keys.add((x.lower(), y))
    if not entry.get("authors"):
        # 구조화가 저자를 못 건진 기관 저자 — 'International Association for the Evaluation of
        # Educational Achievement(IEA) (2021)'는 raw의 '(연도)' 앞이 이름이다(2026-09-18 실측)
        m = re.match(r"^\s*(.{2,140}?)\s*[\.。]?\s*\(\s*(?:" + _YEAR + r")\s*\)", entry.get("raw") or "")
        if m:
            nm = m.group(1).strip().rstrip(".")
            names = {nm, nm.lower()}
            abbr = re.findall(r"\(([A-Z][A-Za-z]{1,10})\)", nm)
            names.update(x.lower() for x in abbr)
            bare = re.sub(r"\([^)]*\)", "", nm).strip()
            # 공동 기관 저자 'CILIP, School Library Association, & School Libraries Group' —
            # 기관마다 전체 이름과 마지막 낱말을 키로(본문은 첫 기관으로 인용한다)
            for part in re.split(r",\s*|\s*&\s*|\s+and\s+", bare):
                part = part.strip()
                if len(part) >= 3:
                    names.add(part.lower())
                    if " " in part:
                        names.add(part.split()[-1].lower())
            for y in years:
                for n in names:
                    keys.add((n, y))
        else:
            title = (entry.get("title") or "")[:12]
            for y in years:
                keys.add((title, y))
    return keys


def _law_key(entry: dict) -> str:
    """법령 항목의 법령명(공백·가운뎃점 제거) — 없으면 ''."""
    raw = (entry.get("raw") or "").strip()
    if entry.get("type") == "law":
        cand = entry.get("title") or (entry.get("authors") or [""])[0] or raw
    elif re.match(r"^" + _LAW_NAME + r"\s*[\.。]?\s*(?:법률|대통령령|교육부령|총리령|조례)\s*제\s*\d+\s*호", raw) \
            or re.match(r"^" + _WEST_LAW_NAME + r"\s*[\.,]\s*" + _LAW_NO, raw):
        cand = raw
    else:
        return ""
    m = re.match(r"^\s*(" + _LAW_NAME + r")", cand)
    if not m:
        # 외국 법률 'Every Student Succeeds Act' — 법령명이 Act로 끝날 때만(단행본 제목 오인 방지)
        m = re.match(r"^\s*(" + _WEST_LAW_NAME + r")(?=\s*(?:[\.,]|$))", cand)
    return _norm_name(m.group(1)) if m else ""


def cross_check(body_text: str, entries: list[dict]) -> dict:
    """본문 인용과 참고문헌 목록 대조 결과.
    {citations_found, cited_not_listed: [...], listed_not_cited: [...]}"""
    citations = extract_citations(body_text)

    all_ref_keys: set[tuple[str, str]] = set()
    per_entry_keys: list[set] = []
    law_keys: dict[str, int] = {}
    for i, e in enumerate(entries):
        ks = _ref_keys(e)
        per_entry_keys.append(ks)
        all_ref_keys |= ks
        lk = _law_key(e)
        if lk:
            law_keys.setdefault(lk, i)

    ref_names = {k[0] for k in all_ref_keys}
    cited_not_listed = []
    law_cite_form = []          # 법령을 (법령명, 연도)로 인용한 곳 — 공포번호로 고칠 것
    matched_keys: set[tuple[str, str]] = set()
    matched_entries: set[int] = set()
    # 본문에 인용된 이름별 연도 — '교육부(2024)'만 인용된 원고에서 목록의 '교육부 (2025)'를
    # 이름이 보인다는 이유로 인용된 것으로 넘기지 않기 위해(2026-09-18 편집위원회 지적)
    cited_years: dict[str, set[str]] = {}
    for c in citations:
        name = c["name"]
        if c.get("co"):
            cited_years.setdefault(name.lower(), set()).add(c["year"])
            continue
        if c.get("law"):
            if c.get("law_year"):
                law_cite_form.append({"name": name, "year": c["law_year"], "snippet": c["snippet"],
                                      "note": LAW_YEAR_NOTE})
            lk = _norm_name(name)
            hit_i = law_keys.get(lk)
            if hit_i is None:
                # 약칭('학교도서관법')이 정식 명칭('학교도서관진흥법')에 포함되는 경우도 인정
                hit_i = next((i for k, i in law_keys.items() if lk and (lk in k or k in lk)), None)
            if hit_i is None:
                cited_not_listed.append({**c, "name_only_match": False,
                                         "note": "법령 — 목록에 '법령명. 공포번호' 항목이 필요"})
            else:
                matched_entries.add(hit_i)
            continue
        cited_years.setdefault(name.lower(), set()).add(c["year"])
        key_candidates = [(name, c["year"]), (name.lower(), c["year"])]
        if " " in name:   # 'Great School Libraries' → 마지막 낱말로도
            key_candidates.append((name.split()[-1].lower(), c["year"]))
        hit = None
        for kc in key_candidates:
            if kc in all_ref_keys:
                hit = kc
                break
        if hit is None and re.fullmatch(r"[가-힣]{4,}", name):
            # 기관명 일부로 적은 인용 — 표의 '광주광역시(2022)' ↔ 목록 '광주광역시교육청 (2022)'.
            # 같은 해 목록 이름이 인용 이름으로 시작하면(또는 그 반대) 같은 문헌으로 본다
            hit = next((k for k in all_ref_keys
                        if k[1] == c["year"] and len(k[0]) >= 4
                        and (k[0].startswith(name) or name.startswith(k[0]))), None)
        if hit is None and re.fullmatch(r"[A-Z][A-Z&\-]{1,9}", name):
            # 약어 인용 '(IFLA, 2021)' ↔ 목록 'International Federation of Library Associations and
            # Institutions (2021). IFLA School Library Manifesto. IFLA.' — 같은 해 항목 원문에 그 약어가
            # 낱말로 들어 있으면 같은 문헌으로 본다(2026-12-02, 한국문헌정보학회지 60(4) 게재 논문)
            acr = re.compile(r"(?<![A-Za-z])" + re.escape(name) + r"(?![A-Za-z])")
            for j, (e_j, ks_j) in enumerate(zip(entries, per_entry_keys)):
                if any(k[1] == c["year"] for k in ks_j) and acr.search(e_j.get("raw") or ""):
                    matched_entries.add(j)
                    hit = next(iter(ks_j))
        if hit:
            matched_keys.add(hit)
        else:
            # 이름만 일치(연도 상이)도 목록 누락으로 보지 않되 메모
            name_only = name in ref_names or name.lower() in ref_names
            cited_not_listed.append({**c, "name_only_match": name_only})

    listed_not_cited = []
    conv_flags = en_conversion_flags(entries)
    # 이름 폴백은 인용 구간을 뺀 본문으로 — '(강봉숙, 박주현, 2019)' 안의 박주현이
    # '박주현 외 (2026)'의 인용 근거가 되지 않게
    body_wo = _PAREN_RE.sub(" ", body_text)
    for rx in (_NARR_KO, _NARR_CJK, _NARR_WEST):
        body_wo = rx.sub(" ", body_wo)
    body_lower = body_wo.lower()
    for i, (e, ks, is_conv) in enumerate(zip(entries, per_entry_keys, conv_flags)):
        if i in matched_entries:
            continue
        if not ks:
            continue
        if is_conv:
            # '국한문 참고문헌의 영문 표기' 항목 — 본문(국문)은 국문 표기로 인용하므로
            # 변환 표기가 본문에 없는 것이 정상이다(2026-09 실측)
            continue
        if _law_key(e):
            # 법령 항목은 본문의 '○○법 제N조'·'[법률 제N호]'·「○○법」 인용으로만 짝지어졌다.
            # 그래도 못 찾았으면 법령명이 본문에 한 번이라도 나오면 인용으로 본다(단순 언급 허용)
            lk = _law_key(e)
            if lk and lk in _norm_name(body_text):
                continue
            # 본문에 법령명이 아예 없으면 아래 일반 규칙으로 '인용 없음' 보고
        if not (ks & matched_keys):
            names = {k[0] for k in ks}
            # 같은 이름이 본문에 다른 연도로 인용돼 있으면 '이름이 보인다'로 넘기지 않는다 —
            # 그 인용은 다른 항목의 것이다. 이 항목의 인용은 없다고 보고 연도를 함께 알린다.
            other_years = set()
            for n in names:
                other_years |= cited_years.get(n.lower(), set())
            other_years.discard(_year4(e))
            if other_years:
                listed_not_cited.append({
                    "raw": e.get("raw", "")[:120],
                    "authors": ", ".join(e.get("authors") or [])[:60],
                    "year": e.get("year", ""),
                    "note": "본문에는 같은 저자의 " + ", ".join(sorted(y for y in other_years if y))
                            + "년 문헌만 인용됨 — 이 항목의 인용 표기 확인",
                })
                continue
            # 인용 표기가 아예 없어도 이름이 본문에 등장하면 인용된 것으로 간주(연도 표기 차이 허용)
            if any((n and len(n) >= 2 and (n in body_wo or n in body_lower)) for n in names):
                continue
            listed_not_cited.append({
                "raw": e.get("raw", "")[:120],
                "authors": ", ".join(e.get("authors") or [])[:60],
                "year": e.get("year", ""),
            })

    # 같은 해에 '부산광역시(2016)'와 '부산광역시교육청(2016)'가 함께 잡히면(표의 지역 칸 + 본문)
    # 짧은 쪽은 긴 쪽의 일부다 — 한 건으로 보고한다
    longer = [(c["name"], c["year"]) for c in cited_not_listed]
    cited_not_listed = [c for c in cited_not_listed
                        if not any(n != c["name"] and y == c["year"] and n.startswith(c["name"])
                                   and len(c["name"]) >= 4 for n, y in longer)]

    # 본문 인용은 있는데 목록에 없는 문헌 ↔ 목록엔 있는데 인용이 없는 같은 해 문헌:
    # 이름 표기가 서로 달라 짝이 안 맞은 것일 수 있다 — '(全国学力・学習状況調査, 2026)' ↔
    # '国立教育政策研究所 (2026)'(2026-09-18 편집위원회 지적 '저자명 불일치'). 후보로 부기한다.
    for c in cited_not_listed:
        if c.get("law") or not c.get("year"):
            continue
        cands = [x for x in listed_not_cited if _norm_year(str(x.get("year", "")))[:4] == c["year"]]
        if cands:
            # 인용 이름과 같은 문자 계열(한자·가나 / 한글 / 로마자) 항목을 앞에 — 표기 차이일 확률이 높다
            def _script(t: str) -> str:
                return ("cjk" if re.search(r"[一-鿿぀-ヿ]", t) else
                        "ko" if re.search(r"[가-힣]", t) else "latin")
            sc = _script(c["name"])
            cands.sort(key=lambda x: 0 if _script(x["raw"]) == sc else 1)
            c["candidates"] = [x["raw"][:60] for x in cands[:3]]

    # 첫 저자와 연도로는 짝이 맞았지만 저자 표기가 목록과 어긋난 인용 — '박현영(2006)' ↔ 목록엔
    # '박현영, 남태우 (2006)'만, '(Fornell & Laker, 1981)' ↔ 'Fornell, C. & Larcker, D. F.'
    forms, cite_form = citation_forms(body_text)
    cited_not_listed += author_form_mismatches(forms, entries)

    return {
        "citations_found": len(citations),
        "cited_not_listed": cited_not_listed,
        "listed_not_cited": listed_not_cited,
        "law_cite_form": law_cite_form,
        "cite_form": cite_form,
    }


# ---------------------------------------------------------------- 국문 원문 ↔ 영문 변환 이름 대조
#
# '국한문 참고문헌의 영문 표기'에 빠진 국문 문헌을 찾으려면 원문과 변환 항목을 짝지어야
# 하는데, DOI·권호면수가 없는 기관 발간물·웹자료·보고서는 지금까지 '유형+연도가 유일'할
# 때만 짝이 됐다. 같은 해 보고서가 여럿이면(교육부 2024·경기도교육청 2024·울산…2024) 전부
# 짝을 못 찾아 누락 판정을 할 수 없었다. 이름으로 한 번 더 짝짓는다 — 사람은 성씨 로마자,
# 기관은 지역·기관 유형 낱말의 영역(2026-09-18 편집위원회 지적: 변환 목록 누락 6건).

_SURNAME_ROMAN = {
    "김": "kim gim", "이": "lee yi rhee ri", "박": "park pak bak", "최": "choi choe", "정": "jung jeong chung cheong",
    "강": "kang gang", "조": "cho jo", "윤": "yoon yun youn", "장": "jang chang", "임": "lim im rim yim",
    "한": "han", "오": "oh o", "서": "seo suh", "신": "shin sin", "권": "kwon gwon kweon", "황": "hwang whang",
    "안": "ahn an", "송": "song", "유": "yoo yu you ryu", "류": "ryu ryoo lyu yu", "홍": "hong",
    "전": "jeon chun jun chon", "고": "ko koh go", "문": "moon mun", "양": "yang", "손": "son sohn",
    "배": "bae pae", "백": "baek paik baik back", "허": "heo hur huh her", "노": "noh roh no ro", "남": "nam",
    "심": "sim shim", "하": "ha", "주": "joo ju chu", "구": "koo gu ku goo", "민": "min", "변": "byun byeon byon pyun",
    "곽": "kwak gwak kwag", "성": "sung seong", "차": "cha", "우": "woo wu", "길": "kil gil", "현": "hyun hyeon",
    "나": "na ra nah la", "도": "do doh", "석": "seok suk sok", "표": "pyo", "채": "chae", "원": "won", "진": "jin chin",
    "옥": "ok", "맹": "maeng", "방": "bang pang", "편": "pyeon pyon pyun", "명": "myung myeong", "천": "cheon chun",
    "공": "kong gong", "함": "ham", "염": "yeom yum youm", "여": "yeo yuh", "소": "so soh", "선": "sun seon",
    "설": "seol sul", "마": "ma mah", "연": "yeon", "위": "wi wee", "기": "ki gi kee", "반": "ban", "왕": "wang",
    "금": "keum geum kum", "육": "yook yuk", "인": "in ihn", "제": "je jae", "모": "mo moh", "탁": "tak",
    "국": "kook guk kuk", "엄": "eom um uhm om", "어": "eo uh", "은": "eun un", "용": "yong", "예": "ye", "봉": "bong",
    "사": "sa", "부": "bu boo", "피": "pi", "감": "gam kam", "태": "tae", "갈": "gal kal", "경": "kyung gyeong kyoung",
    "빈": "bin", "종": "jong", "승": "seung", "시": "si shi", "목": "mok", "지": "ji jee chi", "화": "hwa", "상": "sang",
    "남궁": "namgung namkoong", "황보": "hwangbo", "선우": "sunwoo seonu", "제갈": "jegal", "사공": "sagong",
    "서문": "seomun", "독고": "dokgo", "동방": "dongbang",
}

# 기관명 낱말 → 영문에서 찾을 대체어('|' 구분, 구는 통째로 찾는다). 하나라도 있으면 그 낱말은 맞은 것
_ORG_WORDS = [
    ("서울", "seoul"), ("부산", "busan|pusan"), ("대구", "daegu|taegu"), ("인천", "incheon|inchon"),
    ("광주", "gwangju|kwangju"), ("대전", "daejeon|taejon"), ("울산", "ulsan"), ("세종", "sejong"),
    ("경기", "gyeonggi|kyonggi|kyunggi"), ("강원", "gangwon|kangwon"), ("충청북도", "chungcheongbuk|chungbuk"),
    ("충북", "chungcheongbuk|chungbuk"), ("충청남도", "chungcheongnam|chungnam"), ("충남", "chungcheongnam|chungnam"),
    ("전라북도", "jeollabuk|jeonbuk"), ("전북", "jeollabuk|jeonbuk"), ("전라남도", "jeollanam|jeonnam"),
    ("전남", "jeollanam|jeonnam"), ("경상북도", "gyeongsangbuk|gyeongbuk"), ("경북", "gyeongsangbuk|gyeongbuk"),
    ("경상남도", "gyeongsangnam|gyeongnam"), ("경남", "gyeongsangnam|gyeongnam"), ("제주", "jeju"),
    ("교육부", "ministry of education|moe"), ("문화체육관광부", "ministry of culture|mcst"),
    ("행정안전부", "ministry of the interior|ministry of interior"),
    ("교육연구정보원", "education research|research and information|research & information"),
    ("교육청", "office of education|education office|board of education"),
    ("학술정보원", "research information|keris|education and research information"),
    ("교육과정평가원", "curriculum|evaluation|kice"),
    ("국립중앙도서관", "national library of korea"), ("국회도서관", "national assembly library"),
    ("도서관협회", "library association"), ("도서관", "library|libraries"), ("협회", "association|council"),
    ("학회", "society|association"), ("연구원", "institute|research"), ("연구소", "institute|research"),
    ("진흥원", "promotion|agency|institute|foundation"), ("센터", "center|centre"), ("대학교", "university"),
    ("위원회", "committee|commission|council"), ("재단", "foundation"), ("공단", "corporation|service"),
    ("한국", "korea|korean"), ("국가", "national|korea"), ("국립", "national"),
]
_ORG_SUFFIX = re.compile(r"(교육청|부|원|회|청|센터|협회|재단|연구소|도서관|대학교|학교|공사|공단|위원회|진흥원|평가원|정보원|학회)$")
_PERSON_RE = re.compile(r"^[가-힣]{2,4}$")


def _romanized_surname(west_author: str) -> str:
    a = (west_author or "").strip()
    if not a:
        return ""
    last = a.split(",")[0].strip() if "," in a else a.split()[-1]
    return re.sub(r"[^a-z]", "", last.lower())


def _is_org(ko: str) -> bool:
    return len(ko) >= 5 or bool(_ORG_SUFFIX.search(ko)) or any(w in ko for w, _ in _ORG_WORDS)


def names_compatible(ko_author: str, west_author: str) -> bool:
    """국문 저자(첫 저자)와 영문 변환의 첫 저자가 같은 사람·기관으로 보이는가.

    사람은 성씨 로마자 이형까지 허용(박 → Park/Pak/Bak), 기관은 지역·기관 유형 낱말이
    영문에 모두 있어야 한다('경기도교육청' ↔ 'Gyeonggi Provincial Office of Education').
    모르는 성씨·낱말이면 False — 이 함수는 짝을 늘리는 보조 단서일 뿐이다.
    """
    ko = re.sub(r"\s*(외|등)\s*$", "", (ko_author or "").strip())
    west = re.sub(r"\s+", " ", (west_author or "").lower())
    if not ko or not west:
        return False
    if _PERSON_RE.match(ko) and not _is_org(ko):
        sur = ko[:2] if ko[:2] in _SURNAME_ROMAN and len(ko) >= 3 else ko[:1]
        romans = set((_SURNAME_ROMAN.get(sur) or "").split())
        return bool(romans) and _romanized_surname(west_author) in romans
    hits = 0
    rest = ko
    for word, alts in _ORG_WORDS:
        if word in rest:
            rest = rest.replace(word, " ")
            if not any(alt in west for alt in alts.split("|")):
                return False
            hits += 1
    return hits >= 1


def pair_by_name(ko_entries: list[tuple[int, dict]], conv_entries: list[tuple[int, dict]]) -> dict[int, int]:
    """(인덱스, 항목) 목록끼리 같은 해 + 이름 호환 + 양쪽 유일일 때만 짝짓는다."""
    pairs: dict[int, int] = {}
    cands: dict[int, list[int]] = {}
    for i, a in ko_entries:
        ya = _year4(a) or _norm_year(a.get("year", ""))
        au = (a.get("authors") or [""])[0]
        for j, b in conv_entries:
            yb = _year4(b) or _norm_year(b.get("year", ""))
            if ya != yb or not ya:
                continue
            if names_compatible(au, (b.get("authors") or [""])[0]):
                cands.setdefault(i, []).append(j)
    used: set[int] = set()
    for i, js in cands.items():
        js = [j for j in js if j not in used]
        if len(js) == 1 and sum(1 for k, v in cands.items() if js[0] in v and k != i) == 0:
            pairs[i] = js[0]
            used.add(js[0])
    return pairs
