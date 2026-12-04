# -*- coding: utf-8 -*-
"""문헌 판정(일치, 부분 일치, 미확인)과 항목별 대조 시험 — fieldmatch.compare.

카피킬러 '가짜 출처 검사' 분석(2026-12-04)으로 넣은 기능. 사례는 2025년 KCI 게재 논문 참고문헌
7,911건(audit/kci2025/results.jsonl)을 돌려 나온 오판을 고친 것이다.
실행: python app/test_fieldmatch.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fieldmatch as fm  # noqa: E402

ok = fail = 0


def check(label, got, want):
    global ok, fail
    if got == want:
        ok += 1
    else:
        fail += 1
        print(f"✗ {label}\n   기대 {want!r}\n   실제 {got!r}")


def field(res, key):
    return next((f for f in res["fields"] if f["key"] == key), None)


def st(res, key):
    f = field(res, key)
    return f["state"] if f else None


V = lambda meta, status="verified": {"status": status, "meta": meta, "source": meta.get("source", "")}

print("[1] 판정")
e = {"type": "journal", "lang": "west", "authors": ["Wilson, T. D."], "year": "2000",
     "title": "Recent trends in user studies", "container": "Information Research",
     "volume": "5", "issue": "3", "pages": "1-20"}
m = {"source": "Crossref", "authors": ["Wilson, Tom D."], "year": "2000",
     "title": "Recent Trends in User Studies", "container": "Information Research",
     "volume": "5", "issue": "3", "pages": "1-20"}
check("모두 같으면 일치", fm.compare(e, V(m))["verdict"], "valid")
check("미발견은 미확인", fm.compare(e, {"status": "not_found"})["verdict"], "unconfirmed")
check("다중 DB 미발견은 실존 의심", fm.compare(e, {"status": "suspect"})["verdict"], "suspect")
check("웹 링크는 판정 밖", fm.compare({"type": "web"}, {"status": "link_ok"}), None)
check("RISS 저자 다름(mismatch)은 부분 일치", fm.compare(e, V(m, "mismatch"))["verdict"], "partial")
r = fm.compare(e, V(dict(m, year="2003")))
check("연도 3년 차이는 부분 일치", (r["verdict"], st(r, "year")), ("partial", "diff"))
check("부분 일치는 어긋난 항목 이름을 준다", r["diff"], ["발행연도"])
r = fm.compare(e, V(dict(m, year="2001")))
check("연도 1년 차이는 확인 필요(온라인 선공개)", (r["verdict"], st(r, "year")), ("valid", "review"))
# 다른 문헌을 잘못 인용 — 게재 논문 실측(장 문헌의 DOI를 학술지 논문에 붙임)
r = fm.compare(dict(e, container="Archival Science", volume="19", issue="4", pages="303-327"),
               V(dict(m, container="Archives in a Changing Climate - Part I & Part II", volume="",
                      issue="", pages="101-121")))
check("수록지와 면수가 다르면 부분 일치", (r["verdict"], st(r, "container"), st(r, "pages")),
      ("partial", "diff", "diff"))

print("[2] 저자")
check("성 + 머리글자(KCI 인용 꼴)", fm._cmp_authors(["Sin S. C. J."], ["Sin, Sei-Ching Joanna"])[0], "match")
check("머리글자 + 성", fm._cmp_authors(["T. D. Wilson"], ["Wilson, Tom"])[0], "match")
check("복합 성", fm._cmp_authors(["Cerdan C. M."], ["Cerdan Chiscano, Monica"])[0], "match")
check("KCI 소속 괄호", fm._cmp_authors(["곽승진", "노영희"], ["곽승진(충남대학교)", "노영희(건국대학교)"])[0], "match")
check("빗금으로 이은 저자", fm._cmp_authors(["Harada, V. H.", "Yoshina, J. M."],
                                       ["Harada Violet H/ Yoshina Joan M"])[0], "match")
check("국립중앙도서관 역할 표기", fm._cmp_authors(["김영은", "양영자"],
                                          ["연구책임자: 김영은 ;공동연구자: 양영자,안지연"], "report")[0], "review")
check("기관 저자 부분 이름", fm._cmp_authors(["국가도서관위원회"], ["저자 : 대통령 소속 국가도서관위원회"])[0], "match")
check("한글 이름(자모 분해 회귀)", fm._cmp_authors(["김현지"], ["김현지"])[0], "match")
s, note = fm._cmp_authors(["Mackey, T."], ["Mackey, Thomas P.", "Jacobson, Trudi E."], "journal")
check("학술지 공저자 빠짐은 다름", (s, "공저자 1명 빠짐" in note), ("diff", True))
check("et al.이면 빠짐을 탓하지 않음",
      fm._cmp_authors(["Mackey, T.", "et al."], ["Mackey, Thomas P.", "Jacobson, Trudi E."])[0], "match")
s, note = fm._cmp_authors(["Kim, J.", "Lee, S."], ["Lee, Sun", "Kim, Jin"])
check("저자 순서", (s, note), ("diff", "저자 순서가 다름"))
s, note = fm._cmp_authors(["Smith, A."], ["Brown, Bob", "Jones, Al"])
check("정보원에 없는 저자", (s, note.startswith("정보원에 없는 저자")), ("diff", True))
check("국문 저자 ↔ 로마자 등록은 견주지 않음", fm._cmp_authors(["홍길동"], ["Hong, Gildong"])[0], None)

print("[3] 제목, 수록지, 출판사, 기관")
check("부제 생략은 확인 필요", fm._cmp_title("Basics of Qualitative Research",
                                        "Basics of Qualitative Research: Techniques and Procedures"), "review")
check("괄호 보충만 다름", fm._cmp_title("장서개발지침", "(국립중앙도서관) 장서개발지침"), "match")
check("철자 한 곳", fm._cmp_title("Social media adoption behavior: Consumer innovativeness",
                              "Social media adoption behaviour: Consumer innovativeness"), "review")
check("다른 제목", fm._cmp_title("LIS research and publishing: The forces of change",
                             "Funding acknowledgements in scientific publications"), "diff")
check("국문 제목 ↔ 영문 등록은 견주지 않음", fm._cmp_title("도서관 연구", "A study on libraries"), None)
check("영문 인용 ↔ KCI 영문 제목", fm._cmp_title("A study on libraries", "도서관 연구", "A Study on Libraries"),
      "match")
check("학술지 약어", fm._cmp_container("J. Doc.", "Journal of Documentation"), "match")
check("머리글자 약어", fm._cmp_container("MIS Quarterly", "Management Information Systems Quarterly"), "match")
check("학술대회 이름 어순", fm._cmp_container(
    "WWW '16 Companion: Proceedings of the 25th International Conference Companion on World Wide Web",
    "Proceedings of the 25th International Conference Companion on World Wide Web - WWW '16 Companion"), "match")
check("리포지터리 이름은 견주지 않음", fm._cmp_container(
    "Public Libraries", "San Jose State University Scholar Works"), None)
check("학술지명 오타", fm._cmp_container("한국문헌정학학회지", "한국문헌정보학회지"), "diff")
check("출판사 차이는 확인 필요", fm._cmp_publisher("Jossey-Bass", "Wiley"), "review")
check("출판사 법인 표기", fm._cmp_publisher("학지사", "(주)학지사"), "match")
check("'연세대 대학원'", fm._cmp_institution("연세대 대학원", "연세대학교 대학원"), "match")
check("다른 대학", fm._cmp_institution("한국교육대학교", "한국교원대학교 교육정책대학원"), "diff")

print("[4] 면수, 권호")
check("1쪽 차이", fm._cmp_pages("35-57", "35-58")[0], "review")
check("정보원에 첫 면만", fm._cmp_pages("99-118", "99")[0], "review")
check("축약 면수", fm._cmp_pages("179-91", "179-191")[0], "match")
check("다른 면수", fm._cmp_pages("1-19", "137-155")[0], "diff")
r = fm.compare(dict(e, issue=""), V(m))
check("원고에 호가 없으면 원고에 없음(판정은 일치)", (st(r, "issue"), r["verdict"], r["diff"]),
      ("absent", "valid", ["호"]))
r = fm.compare(dict(e, issue=""), V(dict(m, issue="0")))
check("정보원의 호 0은 없는 것", st(r, "issue"), None)

print(f"\n통과 {ok} / 실패 {fail}")
sys.exit(1 if fail else 0)
