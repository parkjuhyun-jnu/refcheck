# -*- coding: utf-8 -*-
"""파일 파싱: HWP / HWPX / DOCX / PDF / TXT → 텍스트."""
import io
import re
import zipfile
import xml.etree.ElementTree as ET

SUPPORTED_EXTS = {".hwp", ".hwpx", ".docx", ".pdf", ".txt"}

OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"   # HWP 5.0 = OLE2 복합문서


class ParseError(Exception):
    pass


def extract_text(filename: str, data: bytes) -> str:
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == ".txt":
        return _parse_txt(data)
    if ext == ".docx":
        return _parse_docx(data)
    if ext == ".hwpx":
        return _parse_hwpx(data)
    if ext == ".pdf":
        return _parse_pdf(data)
    if ext == ".hwp":
        return _parse_hwp(data)
    raise ParseError(f"지원하지 않는 파일 형식입니다: {ext} (지원: HWP, HWPX, DOCX, PDF, TXT)")


def _parse_txt(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp949", "euc-kr", "utf-16"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", errors="replace")


def _parse_docx(data: bytes) -> str:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ParseError("DOCX 파일을 열 수 없습니다(손상되었거나 DOC 구형 형식일 수 있습니다).")
    try:
        xml_data = zf.read("word/document.xml")
    except KeyError:
        raise ParseError("DOCX 내부 구조를 읽을 수 없습니다.")
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    root = ET.fromstring(xml_data)
    paragraphs = []
    for p in root.iter("{%s}p" % ns["w"]):
        texts = []
        for node in p.iter():
            tag = node.tag.split("}")[-1]
            if tag == "t" and node.text:
                texts.append(node.text)
            elif tag in ("br", "tab"):
                texts.append(" ")
        paragraphs.append("".join(texts))
    return "\n".join(paragraphs)


def _parse_hwp(data: bytes) -> str:
    """HWP 5.0 바이너리(OLE2 복합문서). hwpkit이 순수 파이썬으로 읽는다.

    문단 본문뿐 아니라 표 셀·각주 텍스트도 함께 나온다(2026-08-15 실측).
    """
    if data[:2] == b"PK":            # 확장자만 .hwp로 바꾼 HWPX
        return _parse_hwpx(data)
    try:
        from hwpkit import extract_text_from_hwp
    except ImportError:
        raise ParseError("hwpkit이 설치되어 있지 않습니다. (pip install hwpkit)")
    try:
        text = extract_text_from_hwp(io.BytesIO(data))
    except Exception:
        raise ParseError(_hwp_hint(data))
    if len(re.sub(r"\s", "", text)) < 30:
        # 배포용 문서는 예외 없이 빈 텍스트가 나오기도 한다
        raise ParseError(_hwp_hint(data, empty=True))
    return text


def _hwp_hint(data: bytes, empty: bool = False) -> str:
    """왜 못 읽었는지 짚어 준다. 이미 실패한 뒤에만 부르므로 추정이 틀려도 손해가 적다."""
    if data[:8] != OLE_MAGIC:
        if b"HWP Document File" in data[:64]:
            return ("한글 97 이전(HWP 3.x) 형식입니다. "
                    "한글에서 HWPX 또는 PDF로 저장한 뒤 올려 주세요.")
        return "HWP 파일이 아니거나 손상된 파일입니다."
    flags = _hwp_flags(data)
    if flags & 0x02:
        return "암호가 걸린 HWP 파일입니다. 암호를 푼 뒤 다시 올려 주세요."
    if flags & 0x04:
        return ("배포용으로 잠긴 HWP 파일입니다. "
                "한글에서 HWPX 또는 PDF로 저장한 뒤 올려 주세요.")
    if empty:
        return ("HWP 본문에서 글자를 찾지 못했습니다. "
                "빈 문서이거나 내용이 그림으로만 들어 있을 수 있습니다.")
    return "HWP 파일을 읽지 못했습니다. 한글에서 HWPX 또는 PDF로 저장한 뒤 다시 시도해 주세요."


def _hwp_flags(data: bytes) -> int:
    """FileHeader 속성 4바이트 — bit0 압축, bit1 암호, bit2 배포용."""
    try:
        import olefile
        ole = olefile.OleFileIO(io.BytesIO(data))
    except Exception:
        return 0
    try:
        head = ole.openstream("FileHeader").read(40)
    except Exception:
        return 0
    finally:
        ole.close()
    return int.from_bytes(head[36:40], "little") if len(head) >= 40 else 0


def _parse_hwpx(data: bytes) -> str:
    if data[:8] == OLE_MAGIC:        # 확장자만 .hwpx로 바꾼 구형 HWP
        return _parse_hwp(data)
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ParseError("HWPX 파일을 열 수 없습니다. (파일이 손상되었을 수 있습니다)")
    section_names = sorted(
        n for n in zf.namelist()
        if re.match(r"Contents/section\d+\.xml$", n)
    )
    if not section_names:
        raise ParseError("HWPX 내부에서 본문(section)을 찾을 수 없습니다.")
    paragraphs = []
    for name in section_names:
        try:
            root = ET.fromstring(zf.read(name))
        except ET.ParseError:
            continue
        paragraphs.extend(_hwpx_paragraphs(root))
    return "\n".join(paragraphs)


def _tag(node) -> str:
    return node.tag.split("}")[-1]


def _hwpx_paragraphs(root) -> list[str]:
    """문단(<hp:p>) 단위 텍스트 — 표 칸·글상자의 문단은 저마다 한 줄, 메모(편집위원 코멘트)는 제외.

    예전에는 문단마다 p.iter()로 하위 전부를 긁어 (1) 표 안 문단이 바깥 문단에 한 번,
    제 문단으로 또 한 번 실려 '검사 도구'+'천경록(2006)'이 '도구천경록(2006)'으로 붙고
    (2) 검토용 원고의 메모(fieldBegin type=MEMO) 본문이 참고문헌 항목 사이에 끼어들어
    '교육부 (2024). … 국문 참고문헌에는 표기되어 있으나…'처럼 항목이 망가졌다
    (2026-09-18 편집위원회 검토본 실측). 문단은 자기 run의 글자만 모으고, 안긴 문단은
    따로 한 줄로 낸다.
    """
    memo_ids = set()
    for fb in root.iter():
        if _tag(fb) == "fieldBegin" and (fb.get("type") or "").upper() == "MEMO":
            for sub in fb.iter():
                memo_ids.add(id(sub))
    out: list[str] = []

    def own_text(p) -> str:
        texts: list[str] = []

        def walk(node):
            for child in node:
                t = _tag(child)
                if t == "p" or id(child) in memo_ids:
                    continue                      # 안긴 문단은 제 차례에, 메모는 아예 제외
                if t == "t":
                    if child.text:
                        texts.append(child.text)
                    for g in child:
                        if g.tail:
                            texts.append(g.tail)
                    continue
                walk(child)
        walk(p)
        return "".join(texts)

    for p in root.iter():
        if _tag(p) != "p" or id(p) in memo_ids:
            continue
        txt = own_text(p)
        if txt or out:
            out.append(txt)
    return out


def _pdf_pages(data: bytes) -> list[str]:
    """PDF → 쪽별 텍스트. PyMuPDF가 있으면 그쪽을 먼저 쓴다.

    학회지 PDF(한글에서 만든 2단 조판)에서 pypdf는 줄바꿈을 잃어 참고문헌이 한 덩어리로
    붙어 나온다 — 항목 분리가 무너져 25건이 2건으로 잡힌다(2026-09-23 실측: 한국문헌정보학회지·
    비블리아·정보관리학회지). PyMuPDF는 줄바꿈과 구두점 뒤 공백을 지켜 항목이 제대로 나뉜다.
    설치돼 있지 않거나 실패하면 종전처럼 pypdf로 간다.
    """
    try:
        import fitz  # PyMuPDF
        with fitz.open(stream=data, filetype="pdf") as doc:
            pages = []
            for p in doc:
                t = p.get_text() or ""
                if _hangul_spaces_lost(t):
                    t = _pdf_page_spaced(p) or t
                pages.append(t)
        if len(re.sub(r"\s", "", "".join(pages))) >= 30:
            return pages
    except Exception:
        pass
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ParseError("PDF를 읽을 수 있는 라이브러리가 없습니다. (pip install pymupdf pypdf)")
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception:
        raise ParseError("PDF 파일을 열 수 없습니다.")
    out = []
    for page in reader.pages:
        try:
            out.append(page.extract_text() or "")
        except Exception:
            out.append("")
    return out


def _hangul_spaces_lost(text: str) -> bool:
    """한글 사이 띄어쓰기가 거의 없는 쪽인가.

    한국문헌정보학회지 조판 PDF(편집 교정본, 발행본)는 한글 낱말 사이에 공백 글자를 넣지 않고
    글자 위치만 띄워 둔다. 그래서 추출하면 '공공도서관이용자의도서관불안에관한연구'처럼 붙고,
    본문 대조가 '유도하는데유용한박현영(2006)'을 저자명으로 읽었다(2026-12-02 실측). 보통 한국어
    글은 음절 서넛마다 띄어 쓰므로 한글 1,000자에 공백이 80개도 안 되면 잃은 것으로 본다.
    """
    n_hangul = len(re.findall(r"[가-힣]", text))
    if n_hangul < 50:
        return False
    n_space = len(re.findall(r"(?<=[가-힣]) (?=[가-힣])", text))
    return n_space / n_hangul < 0.08


def _is_hangul(ch: str) -> bool:
    return "가" <= ch <= "힣"


def _pdf_page_spaced(page) -> str:
    """글자 상자 사이 간격으로 띄어쓰기를 되살려 쪽 텍스트를 만든다(PyMuPDF rawdict).

    앞 글자 오른쪽 끝과 다음 글자 왼쪽 끝 사이가 글자 크기의 0.15배를 넘으면 공백을 넣는다.
    블록과 줄 순서는 get_text()와 같아 2단 조판의 읽는 순서가 바뀌지 않는다.
    """
    try:
        raw = page.get_text("rawdict")
    except Exception:
        return ""
    lines = []
    for b in raw.get("blocks", []):
        for ln in b.get("lines", []):
            s, prev = "", None
            for sp in ln.get("spans", []):
                size = sp.get("size") or 10
                for c in sp.get("chars", []):
                    ch = c.get("c", "")
                    # 한글이 낀 자리에서만 띄운다 — 양쪽 정렬로 벌어진 로마자 글자 사이까지 띄우면
                    # 'Journal of the'가 'Journ al of t he'로 깨졌다(로마자 낱말 사이에는 공백 글자가 있다)
                    if prev is not None and ch != " " and s and not s.endswith(" ") \
                            and (_is_hangul(ch) or _is_hangul(s[-1])) \
                            and c["bbox"][0] - prev[2] > 0.15 * size:
                        s += " "
                    s += ch
                    prev = c["bbox"]
            lines.append(s)
    return "\n".join(lines) + "\n"


_PAGE_NUM_RE = re.compile(r"^[\-–—\s]*\d{1,4}[\-–—\s]*$")


def _strip_running_heads(pages: list[str]) -> list[str]:
    """쪽마다 되풀이되는 머리글·꼬리글과 쪽 번호를 걷어낸다.

    학회지 PDF는 쪽마다 '한국문헌정보학회지제60권제3호2026'과 쪽 번호가 붙는데, 이것이
    참고문헌 사이에 끼어들어 바로 뒤 항목의 저자명에 달라붙는다(2026-09-23 실측).
    여러 쪽에 같은 꼴로 나타나는 줄만 지우므로 본문은 건드리지 않는다.
    """
    if len(pages) < 3:
        return pages
    edge = []
    for p in pages:
        lines = [ln.strip() for ln in p.splitlines() if ln.strip()]
        edge += lines[:2] + lines[-2:]
    # 공백도 뺀다 — 띄어쓰기를 되살린 쪽과 아닌 쪽의 머리글('한국문헌정보학회지 제60권 제4호 2026' /
    # '한국문헌정보학회지제60권제4호2026')이 같은 줄로 세어지게(2026-12-02 실측)
    norm = lambda s: re.sub(r"\d+", "#", re.sub(r"\s+", "", s))
    freq: dict[str, int] = {}
    for ln in edge:
        freq[norm(ln)] = freq.get(norm(ln), 0) + 1
    repeat = {k for k, n in freq.items() if n >= max(3, int(len(pages) * 0.4))}
    out = []
    for p in pages:
        lines = p.splitlines()
        n = len(lines)
        if n < 5:                      # 짧은 쪽(표지·속지)은 손대지 않는다 — 본문까지 지울 위험
            out.append(p)
            continue
        keep = []
        for i, ln in enumerate(lines):
            s = ln.strip()
            if s and (i < 2 or i >= n - 2) and (norm(s) in repeat or _PAGE_NUM_RE.match(s)):
                continue               # 후보를 모은 자리(위·아래 두 줄)에서만 지운다
            keep.append(ln)
        out.append("\n".join(keep))
    return out


def _join_vertical_heading(text: str) -> str:
    """'참\\n고\\n문\\n헌'처럼 한 글자씩 끊긴 표제를 한 줄로 되돌린다(자간을 벌린 표제)."""
    return re.sub(r"(?m)^(?:[가-힣A-Za-z]\n){2,}[가-힣A-Za-z]$",
                  lambda m: m.group(0).replace("\n", ""), text)


def _parse_pdf(data: bytes) -> str:
    pages = _strip_running_heads(_pdf_pages(data))
    text = _join_vertical_heading("\n".join(pages))
    if len(re.sub(r"\s", "", text)) < 30:
        raise ParseError("PDF에서 텍스트를 추출할 수 없습니다. 스캔본 PDF라면 OCR 처리 후 다시 시도해 주세요.")
    return text
