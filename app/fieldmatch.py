# -*- coding: utf-8 -*-
"""원고에 적은 서지와 정보원이 준 서지를 항목별로 대조하고 문헌 판정을 매긴다.

카피킬러 '가짜 출처 검사'(2026-12 분석)는 문헌마다 제목, 저자, 발행처, 발행연도를
'일치/불일치/확인 필요'로 대조하고, 문헌 판정을 일치(VALID), 부분일치(PARTIAL),
미확인(UNCONFIRMED)으로 나눈다. refcheck도 같은 틀로 보여 준다(2026.12.04-01).

- valid: 정보원에서 같은 문헌을 찾았고 대조한 항목이 모두 맞다.
- partial: 같은 문헌을 찾았으나 어긋난 항목이 있다(오탈자, 다른 판, 다른 문헌일 수 있음).
- unconfirmed: 정보원에서 찾지 못했다(DB 미수록 자료일 수도 있다).
- suspect: 다중 국제 DB에서 찾지 못한 서양 문헌(AI가 만든 가짜 출처일 위험이 크다).
- None: 웹 자료, 법령 외 대조 생략 항목 등 판정 대상이 아닌 것.

원고 쪽 서지는 자동 교정 전 값을 넘겨야 한다('내 원고'와 비교하는 것이 목적).
"""
import re
import unicodedata

# 항목 상태 — 화면과 보고서가 같은 이름을 쓴다
MATCH, DIFF, REVIEW, ABSENT = "match", "diff", "review", "absent"
STATE_LABEL = {MATCH: "일치", DIFF: "다름", REVIEW: "확인 필요", ABSENT: "원고에 없음"}
VERDICT_LABEL = {"valid": "일치", "partial": "부분 일치", "unconfirmed": "미확인", "suspect": "실존 의심"}

_HANGUL = re.compile(r"[가-힣]")
_ETAL = re.compile(r"\bet\s*al\b|^\s*외\s*$|…|\.\.\.", re.I)
_STOP = {"of", "the", "and", "for", "in", "on", "a", "an", "&", "de", "la", "des", "und", "fur", "für"}


def _plain(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or ""))
    # NFKD는 한글 음절도 자모로 나누므로, 발음 구별 기호만 지운 뒤 NFC로 다시 합친다
    s = unicodedata.normalize("NFC", "".join(ch for ch in s if not unicodedata.combining(ch)))
    s = re.sub(r"<[^>]+>", "", s)          # Crossref 제목의 <i>, <sub> 태그
    s = s.replace("&amp;", "&")
    return s.lower()


def norm(s) -> str:
    """띄어쓰기, 문장 부호, 대소문자, 발음 구별 기호를 지운 비교용 문자열."""
    return re.sub(r"[^0-9a-z가-힣]", "", _plain(s))


def _has_hangul(s) -> bool:
    return bool(_HANGUL.search(str(s or "")))


# ---------------------------------------------------------------- 제목

def _cmp_title(mine: str, off: str, off_en: str = "") -> str | None:
    if not mine or not off:
        return None
    if _has_hangul(mine) != _has_hangul(off):
        # 국문 문헌의 영문 인용 — 정보원의 영문 제목과 견준다. 없으면 표기 언어가 다를 뿐이라 대조하지 않는다
        if off_en and not _has_hangul(mine):
            off = off_en
        else:
            return None
    a, b = norm(mine), norm(off)
    if not a or not b:
        return None
    if a == b:
        return MATCH
    # 괄호 속 보충('(Data Cleaning)', 국립중앙도서관의 '(국립중앙도서관) 장서개발지침',
    # '[electronic resource]')을 빼고 한 번 더 견준다
    strip = lambda s: norm(re.sub(r"\s*[(\[（][^)\]）]*[)\]）]", " ", str(s)))
    a2, b2 = strip(mine), strip(off)
    if a2 and a2 == b2:
        return MATCH
    # '제목: 부제'와 '제목' — 정보원이 부제를 빼고 등록하거나(Crossref subtitle 칸 분리)
    # 원고가 부제를 줄인 것, 정보원이 총서명이나 상위 제목을 앞에 붙인 것('Publishing: The peer-review
    # scam'). 부제 생략도 기준 위반이지만 다른 문헌으로 오해하게 두지 않는다
    for x, y in ((a, b), (a2, b2)):
        short, long_ = (x, y) if len(x) < len(y) else (y, x)
        if short and short in long_ and len(short) >= (5 if _has_hangul(short) else 7):
            return REVIEW
    import difflib
    if difflib.SequenceMatcher(None, a2 or a, b2 or b).ratio() >= 0.93:
        return REVIEW       # 철자 한두 곳(behavior/behaviour, 오타) — 같은 문헌, 표기만 확인
    return DIFF


# ---------------------------------------------------------------- 저자

_INITIAL = re.compile(r"(?:[A-Za-z]\.?){1,3}(?:-[A-Za-z]\.?)?")


def _author_tokens(name: str) -> tuple[str, set[str]]:
    """(성 비교 열쇠, 이름 전체 낱말 집합). 국문 이름은 띄어쓰기를 지운 이름 전체가 열쇠다."""
    name = str(name or "").strip()
    if not name:
        return "", set()
    if _has_hangul(name):
        k = norm(name)
        return k, {k}
    words = {norm(t) for t in re.split(r"[\s,]+", name) if len(norm(t)) > 1}
    if "," in name:
        fam = name.split(",")[0]
    else:
        toks = [t for t in re.split(r"\s+", name) if t]
        if len(toks) >= 2 and all(_INITIAL.fullmatch(t) for t in toks[1:]):
            fam = toks[0]                      # 'Sin S. C. J.' — KCI 인용 꼴(성 + 머리글자)
        elif len(toks) >= 2 and all(_INITIAL.fullmatch(t) for t in toks[:-1]):
            fam = toks[-1]                     # 'T. D. Wilson'
        elif len(toks) > 3:
            return norm(name), words           # 기관명
        else:
            fam = toks[-1] if toks else name   # 'Colleen Victoria Addison'
    return norm(fam), words


def _same_author(m: tuple[str, set[str]], o: tuple[str, set[str]]) -> bool:
    mk, _ = m
    ok, ow = o
    if not mk or not ok:
        return False
    if mk == ok:
        return True
    # 복합 성 — 'Cerdan C. M.' ↔ 'Cerdan Chiscano, Monica', 'Padilla Gutierrez' ↔ 'Gutierrez, … Padilla'
    if len(mk) >= 3 and len(ok) >= 3 and (mk.startswith(ok) or ok.startswith(mk)):
        return True
    # 기관 저자 — '국가도서관위원회' ↔ '대통령 소속 국가도서관위원회'
    if _has_hangul(mk) and min(len(mk), len(ok)) >= 4 and (mk in ok or ok in mk):
        return True
    return mk in ow


_ROLE = re.compile(r"^[^:：]{1,12}[:：]\s*")
_ROLE_TAIL = re.compile(r"\s*(?:\[\s*편\s*\]|편저|편역|공저|공편|지음|옮김|엮음|외\s*지음|편|저|역|著|編|譯)\s*$")


def _split_off_authors(off: list) -> list[str]:
    """정보원 저자 칸 정리.

    KCI는 소속을 괄호로 붙이고('홍길동(전남대학교)'), 국립중앙도서관과 카카오 책은 여러 저자를
    빗금으로 한 줄에 주며('Harada Violet H/ Yoshina Joan M'), 국립중앙도서관 보고서는 역할을
    붙여 쌍반점과 쉼표로 늘어놓는다('연구책임자: 김영은 ;공동연구자: 양영자,안지연').
    """
    out = []
    for a in off or []:
        a = str(a)
        parts = re.split(r"\s*[/;]\s*", a)
        if _has_hangul(a):
            parts = [x for p in parts for x in re.split(r"\s*,\s*", p)]
        for x in parts:
            x = re.sub(r"\s*[(（][^)）]*[)）]", "", x).strip()
            x = _ROLE.sub("", x).strip()
            x = _ROLE_TAIL.sub("", x).strip()
            if x:
                out.append(x)
    return out


def _cmp_authors(mine: list, off: list, etype: str = "") -> tuple[str | None, str]:
    mine = [a for a in (mine or []) if str(a).strip()]
    off = _split_off_authors(off)
    if not mine or not off:
        return None, ""
    etal = any(_ETAL.search(str(a)) for a in mine)
    mine_names = [a for a in mine if not _ETAL.search(str(a))]
    if not mine_names:
        return None, ""
    if _has_hangul(mine_names[0]) != _has_hangul(off[0]):
        return None, ""     # 국문 저자 ↔ 로마자 등록 — 로마자 표기가 여럿이라 견줄 수 없다
    mt = [_author_tokens(a) for a in mine_names]
    ot = [_author_tokens(a) for a in off]
    pos = []
    missing = []
    for i, m in enumerate(mt):
        j = next((j for j, o in enumerate(ot) if _same_author(m, o)), -1)
        if j < 0:
            missing.append(mine_names[i])
        pos.append(j)
    # 기관 저자 — 'OECD' ↔ 'Organisation for Economic Co-operation and Development'는 견주지 않는다
    if len(mine_names) == 1 and len(off) == 1 and missing:
        return REVIEW, "저자 표기가 정보원과 다름(기관명 줄임이나 표기 차이일 수 있음)"
    if missing:
        return DIFF, "정보원에 없는 저자: " + ", ".join(str(m) for m in missing[:3])
    if not etal and len(off) > len(mine_names) and len(off) <= 20:
        msg = f"공저자 {len(off) - len(mine_names)}명 빠짐: 정보원 {len(off)}명, 원고 {len(mine_names)}명"
        # 단행본과 보고서는 정보원이 편자, 연구진, 역자까지 저자 칸에 넣는 일이 흔해 확인만 권한다
        return (REVIEW if etype in ("book", "report") else DIFF), msg
    if pos != sorted(pos):
        return DIFF, "저자 순서가 다름"
    return MATCH, ""


# ---------------------------------------------------------------- 수록지, 발행처

def _abbrev_of(short: str, full: str) -> bool:
    """'J. Doc.'가 'Journal of Documentation'의 줄임인가 — 낱말마다 앞부분이 같으면 줄임으로 본다."""
    st = [t for t in re.split(r"[\s.]+", _plain(short)) if t and t not in _STOP]
    ft = [t for t in re.split(r"[^0-9a-z]+", _plain(full)) if t and t not in _STOP]
    if not st or len(st) > len(ft):
        return False
    j = 0
    for t in st:
        t = re.sub(r"[^0-9a-z]", "", t)
        while j < len(ft) and not ft[j].startswith(t):
            j += 1
        if j >= len(ft):
            return False
        j += 1
    return True


_REPO = re.compile(r"repositor|scholar\s*works|research online|digital commons|eprints|archive ouverte|"
                   r"institutional|zenodo|figshare|ssrn|arxiv|preprint|doaj|directory of open|"
                   r"university(?!.*(?:journal|review|quarterly|proceedings|press))", re.I)


def _acronym_equiv(a: str, b: str) -> bool:
    """'MIS Quarterly' ↔ 'Management Information Systems Quarterly', 'ACM Transactions' ↔
    'Association for Computing Machinery Transactions' — 대문자 약어 낱말이 상대 쪽 낱말들의
    머리글자와 같으면 같은 이름으로 본다."""
    for short, full in ((a, b), (b, a)):
        st = [t for t in re.split(r"[^0-9A-Za-z]+", short) if t]
        ft = [t for t in re.split(r"[^0-9A-Za-z]+", full) if t and t.lower() not in _STOP]
        if not st or not any(t.isupper() and len(t) >= 2 for t in st):
            continue
        j, ok = 0, True
        for t in st:
            if t.lower() in _STOP:
                continue
            if t.isupper() and len(t) >= 2:
                n = len(t)
                if "".join(w[0] for w in ft[j:j + n]).upper() == t:
                    j += n
                    continue
            if j < len(ft) and ft[j].lower() == t.lower():
                j += 1
                continue
            ok = False
            break
        if ok and j == len(ft):
            return True
    return False


def _cmp_container(mine: str, off: str) -> str | None:
    if not mine or not off:
        return None
    if _REPO.search(str(off)) and not _REPO.search(str(mine)):
        return None     # OpenAlex, CORE가 수록지 자리에 기관 리포지터리 이름을 준 경우
    if _has_hangul(mine) != _has_hangul(off):
        return None
    a, b = norm(mine), norm(off)
    if a == b or re.sub(r"^the", "", a) == re.sub(r"^the", "", b):
        return MATCH
    if not _has_hangul(mine) and (_abbrev_of(mine, off) or _abbrev_of(off, mine) or _acronym_equiv(mine, off)):
        return MATCH
    # '한국문헌정보학회지' ↔ '한국문헌정보학회지 = Journal of …' 처럼 병기가 붙은 등록명
    if (a in b or b in a) and min(len(a), len(b)) >= 6:
        return MATCH
    wa = {t for t in re.split(r"[^0-9a-z가-힣']+", _plain(mine)) if t and t not in _STOP}
    wb = {t for t in re.split(r"[^0-9a-z가-힣']+", _plain(off)) if t and t not in _STOP}
    if wa and wb and len(wa & wb) / min(len(wa), len(wb)) >= 0.8:
        return MATCH        # 학술대회 자료집 이름의 어순 차이('WWW '16 Companion: Proceedings …')
    return DIFF


_PUB_NOISE = re.compile(
    r"\(\s*[주유재사합]\s*\)|㈜|주식회사|유한회사|재단법인|사단법인|도서출판|출판부|출판사|출판|"
    r"\b(?:inc|ltd|co|corp|company|publishers?|publishing|press|books|group|llc|gmbh)\b\.?", re.I)


def _cmp_publisher(mine: str, off: str) -> str | None:
    if not mine or not off:
        return None
    if _has_hangul(mine) != _has_hangul(off):
        return None
    a = norm(_PUB_NOISE.sub("", _plain(mine)))
    b = norm(_PUB_NOISE.sub("", _plain(off)))
    if not a or not b:
        return None
    if a == b or a in b or b in a:
        return MATCH
    # 단행본은 임프린트, 배급사, 판이 갈리고, 보고서는 발행기관과 연구기관이 따로 있어 정보원이
    # 다른 쪽을 등록하는 일이 흔하다(게재 논문 7,911건 실측) — 판정을 바꾸지 않고 확인만 권한다
    return REVIEW


def _cmp_institution(mine: str, off: str) -> str | None:
    if not mine or not off:
        return None
    if _has_hangul(mine) != _has_hangul(off):
        return None
    def cut(s):
        s = re.sub(r"([가-힣])대(?=\s|$)", r"\1대학교", str(s).strip())   # '연세대 대학원'
        return norm(re.sub(r"(대학원대학교|대학교).*$", r"\1", s))
    a, b = cut(mine), cut(off)
    if a == b or a in b or b in a:
        return MATCH
    return DIFF


# ---------------------------------------------------------------- 연도, 권호, 면수

def _year4(s) -> str:
    m = re.search(r"(1[5-9]\d{2}|20\d{2})", str(s or ""))
    return m.group(1) if m else ""


def _cmp_year(mine: str, off: str, etype: str) -> tuple[str | None, str]:
    a, b = _year4(mine), _year4(off)
    if not a or not b:
        return None, ""
    if a == b:
        return MATCH, ""
    if etype in ("book", "report") and abs(int(a) - int(b)) >= 1:
        return REVIEW, "다른 판이나 쇄일 수 있음"
    if abs(int(a) - int(b)) == 1:
        if etype == "thesis":
            return REVIEW, "제출 연도와 학위 수여 연도가 다를 수 있음"
        # 온라인 선공개 연도와 권호 발행 연도가 갈리는 일이 흔하다
        return REVIEW, "온라인 선공개 연도와 권호 연도가 다를 수 있음"
    return DIFF, ""


def _num(s) -> str:
    m = re.search(r"\d+", str(s or ""))
    return str(int(m.group(0))) if m else ""


def _cmp_num(mine: str, off: str) -> str | None:
    a, b = _num(mine), _num(off)
    if not a or not b:
        return None
    return MATCH if a == b else DIFF


def _page_bounds(p: str):
    m = re.match(r"\s*[a-zA-Z]?(\d+)\s*[-–~]\s*[a-zA-Z]?(\d+)\s*$", str(p or ""))
    if not m:
        m1 = re.match(r"\s*[a-zA-Z]?(\d+)\s*$", str(p or ""))
        return (int(m1.group(1)), int(m1.group(1))) if m1 else None
    a, b = m.group(1), m.group(2)
    if int(b) < int(a) and len(b) < len(a):      # '179-91'
        b = a[: len(a) - len(b)] + b
    return int(a), int(b)


def _cmp_pages(mine: str, off: str) -> tuple[str | None, str]:
    a, b = _page_bounds(mine), _page_bounds(off)
    if not a or not b:
        return None, ""
    if a == b:
        return MATCH, ""
    if (abs(a[0] - b[0]) <= 1 and a[1] == b[1]) or (a[0] == b[0] and abs(a[1] - b[1]) <= 1):
        return REVIEW, "1쪽 차이는 등록 오류가 흔함 — 발행본 면수를 따르세요"
    if a[0] == b[0] and a[0] == a[1]:
        return REVIEW, "원고에 첫 면만 있음"
    if a[0] == b[0] and b[0] == b[1]:
        return REVIEW, "정보원에 첫 면만 등록됨"
    return DIFF, ""


# ---------------------------------------------------------------- 전체

_LABEL = {"title": "제목", "authors": "저자", "container": "수록지", "publisher": "출판사",
          "institution": "수여기관", "year": "발행연도", "volume": "권", "issue": "호", "pages": "면수"}


def _fields_for(etype: str) -> list[str]:
    if etype == "journal":
        return ["title", "authors", "container", "year", "volume", "issue", "pages"]
    if etype in ("book", "report"):
        return ["title", "authors", "publisher", "year"]
    if etype == "thesis":
        return ["title", "authors", "institution", "year"]
    if etype in ("conference", "book_chapter"):
        return ["title", "authors", "container", "year"]
    return ["title", "authors", "year"]


def _show(v) -> str:
    if isinstance(v, (list, tuple)):
        v = [str(x) for x in v if str(x).strip()]
        return "; ".join(v[:8]) + (f" 외 {len(v) - 8}명" if len(v) > 8 else "")
    return str(v or "").strip()


def compare(entry: dict, v: dict | None) -> dict | None:
    """문헌 하나의 판정과 항목별 대조.

    반환: {verdict, fields: [{key, label, mine, off, state, note}], diff: [label…], source}
    또는 None(판정 대상 아님).
    """
    v = v or {}
    st = v.get("status") or ""
    etype = entry.get("type") or ""
    if st == "not_found":
        return {"verdict": "unconfirmed", "fields": [], "diff": [], "source": ""}
    if st == "suspect":
        return {"verdict": "suspect", "fields": [], "diff": [], "source": ""}
    if st not in ("verified", "mismatch"):
        return None
    meta = v.get("meta") or {}
    src = meta.get("source") or v.get("source") or ""
    if etype == "law" or not meta:
        # 법령(국가법령정보센터)과 서지 없이 DOI만 확인된 경우 — 항목 대조 없이 판정만
        return {"verdict": "valid" if st == "verified" else "partial", "fields": [], "diff": [], "source": src}
    fields = []
    for k in _fields_for(etype):
        mine, off = entry.get(k), meta.get(k)
        note = ""
        if k == "title":
            state = _cmp_title(mine, off, meta.get("title_en", ""))
        elif k == "authors":
            state, note = _cmp_authors(mine, off, etype)
        elif k == "container":
            state = _cmp_container(mine, off)
        elif k == "publisher":
            state = _cmp_publisher(mine, off)
        elif k == "institution":
            state = _cmp_institution(mine, off or meta.get("publisher"))
            off = off or meta.get("publisher")
        elif k == "year":
            state, note = _cmp_year(mine, off, etype)
        elif k == "pages":
            if not mine and entry.get("article_no"):
                mine = entry["article_no"]
            state, note = _cmp_pages(mine, off)
        else:
            state = _cmp_num(mine, off)
        if state is None:
            # 원고에 없는 권, 호, 면수를 정보원이 주면 '원고에 없음'으로 알린다(학술지 논문만)
            if etype == "journal" and k in ("volume", "issue", "pages") and not _show(mine)                     and _show(off) and _num(off) not in ("", "0"):
                state = ABSENT
            else:
                continue
        fields.append({"key": k, "label": _LABEL[k], "mine": _show(mine), "off": _show(off),
                       "state": state, "note": note})
    diff = [f["label"] for f in fields if f["state"] in (DIFF, ABSENT)]
    if st == "mismatch":
        verdict = "partial"
    else:
        verdict = "partial" if any(f["state"] == DIFF for f in fields) else "valid"
    return {"verdict": verdict, "fields": fields, "diff": diff, "source": src}
