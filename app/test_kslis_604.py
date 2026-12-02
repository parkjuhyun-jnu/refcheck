# -*- coding: utf-8 -*-
"""한국문헌정보학회지 60(4) 편집 경과 회귀 테스트(네트워크 불필요).

박주현, 이명규 (2026). 문헌정보학 분야 리터러시 연구의 지적구조 분석. 한국문헌정보학회지,
60(4), 441-463. 게재 확정 뒤 편집위원회가 참고문헌과 내주 형식을 고치라고 메모 7건을 달았다
(2026-11-22). 최종 제출본(11-18)을 refcheck 규칙 경로로 돌려 그 메모를 모두 다시 잡고,
게재본(편집 반영본)에서는 아무것도 잡지 않는 것을 기준으로 삼는다.

  메모 1, 3  본문 미국 법률 인용 (법령명, 연도) → (법령명, 공포번호)
  메모 2     참고문헌 'No Child Left Behind Act of 2001, Pub. L. No. 107-110 (2002).' → 온점, 연도 삭제
  메모 4, 5  'Eds.' 'Ed.' → 소문자
  메모 6, 7  본문의 「도서관법」 제4조, 「독서문화진흥법」이 목록에 없음

같은 원고에서 함께 드러난 규칙 경로의 오판도 고정한다(연도 없는 법령 항목이 앞 항목에 붙음,
기관 저자의 and 분리, 약어 인용, 과제 번호, 'Act No.' 영문 표기 유형 등).
실행: python app/test_kslis_604.py
"""
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).parent))

import crosscheck  # noqa: E402
import extract  # noqa: E402
import formatter  # noqa: E402
import main  # noqa: E402
import rules  # noqa: E402

_PASS = 0


def ok(cond, label):
    global _PASS
    assert cond, f"실패: {label}"
    _PASS += 1
    print(f"  ✓ {label}")


def fmt(s: str) -> str:
    return formatter.format_entry(rules.structure_entry(s))


print("[1] 외국 법률 — '법령명. 공포번호.'(메모 2)")
ok(fmt("No Child Left Behind Act of 2001, Pub. L. No. 107-110 (2002).")
   == "No Child Left Behind Act of 2001. Pub. L. No. 107-110.", "NCLB 쉼표 → 온점, (2002) 삭제")
ok(fmt("Every Student Succeeds Act. Pub. L. No. 114-95. Available: https://www.govinfo.gov/app/details/PLAW-114publ95")
   == "Every Student Succeeds Act. Pub. L. No. 114-95. Available: https://www.govinfo.gov/app/details/PLAW-114publ95",
   "게재본 꼴은 그대로(주소 뒤에 마침표를 붙이지 않음)")
ok(fmt("The Archives and Public Records Management Act. Chapter A-26.11.")
   == "The Archives and Public Records Management Act. Chapter A-26.11.", "공통기준 예시 그대로")
ok(fmt("도서관법. 법률 제21588호.") == "도서관법. 법률 제21588호.", "한국 법령 그대로")
for s, want in (("Libraries Act. Act No. 21588.", "Libraries Act. Act No. 21588."),
                ("Reading Culture Promotion Act. Act No. 21447.", "Reading Culture Promotion Act. Act No. 21447.")):
    e = rules.structure_entry(s)
    ok(e["type"] == "law" and formatter.format_entry(e) == want, f"영문 표기 '{s}' → 법령 유형, 그대로")

tip = {"rule": "법령은 연도 없이 '법령명. 공포번호.'", "topic": "법령", "label": ""}
ok(main._tip_applies(tip, {"type": "law", "raw": "No Child Left Behind Act of 2001, Pub. L. No. 107-110 (2002)."}),
   "연도 붙은 미국 법률에는 법령 작성 제안")
ok(not main._tip_applies(tip, {"type": "law", "raw": "Every Student Succeeds Act. Pub. L. No. 114-95. Available: https://x.org"}),
   "이미 고친 미국 법률에는 제안 없음")

print("[2] 편자 표시 — 소문자(메모 4, 5)")
ok(fmt("Mullis, I. V. S. & Martin, M. O. Eds. (2019). PIRLS 2021 Assessment Frameworks. Chestnut Hill, MA: "
       "TIMSS & PIRLS International Study Center, Boston College.")
   .startswith("Mullis, I. V. S. & Martin, M. O. eds. (2019). PIRLS 2021 Assessment Frameworks."),
   "'Eds.' → 'eds.', 저자 두 명 그대로(종전: 'Martin, & Eds, M. O.')")
ok(fmt("Schvaneveldt, R. W. Ed. (1990). Pathfinder Associative Networks: Studies in Knowledge Organization. "
       "Norwood, NJ: Ablex.").startswith("Schvaneveldt, R. W. ed. (1990). Pathfinder"), "'Ed.' → 'ed.'")
ok(fmt("Hillman, D. I. & Westbrooks, E. L. (Eds.). (2004). Metadata in Practice. Chicago: American Library Association.")
   .startswith("Hillman, D. I. & Westbrooks, E. L. eds. (2004)."), "'(Eds.)' 괄호형 → 'eds.'")
ok(fmt("Hillman, D. I. & Westbrooks, E. L. ed. (2004). Metadata in Practice. Chicago: American Library Association.")
   .startswith("Hillman, D. I. & Westbrooks, E. L. ed. (2004)."), "공통기준 예시 'ed.' 그대로")
ok(formatter.editor_mark("Eds.") == "eds." and formatter.editor_mark("(Ed.)") == "ed."
   and formatter.editor_mark("Translated by") == "Translated by", "AI 구조화의 author_note도 같은 규칙")

print("[3] 항목 분리 — 연도 없는 법령, 주소로 끝난 줄, PDF 접힌 줄")
sec = ("Callon, M., Courtial, J. P., Turner, W. A., & Bauin, S. (1983). From translations to problematic networks: "
       "an introduction to co-word analysis. Social Science Information, 22(2), 191-235. https://doi.org/10.1177/053901883022002003\n"
       "Every Student Succeeds Act. Pub. L. No. 114-95. Available: https://www.govinfo.gov/app/details/PLAW-114publ95\n"
       "International Federation of Library Associations and Institutions & UNESCO (2022). IFLA-UNESCO Public Library "
       "Manifesto 2022. IFLA Repository. Available: https://repository.ifla.org/items/0cd26664\n"
       "International Federation of Library Associations and Institutions (2021). IFLA School Library Manifesto. IFLA.\n"
       "Mullis, I. V. S. & Martin, M. O. eds. (2019). PIRLS 2021 Assessment Frameworks. Chestnut Hill, MA: TIMSS & PIRLS "
       "International Study Center, Boston College.\n"
       "No Child Left Behind Act of 2001, Pub. L. No. 107-110 (2002).\n"
       "Schvaneveldt, R. W. ed. (1990). Pathfinder Associative Networks: Studies in Knowledge Organization.\n"
       "Norwood, NJ: Ablex.\n"
       "이병기(2019). '2015 개정교육과정'에따른'도서관과정보생활' 교육과정의개정방향에관한연구.\n"
       "한국문헌정보학회지, 53(2), 49-68. https://doi.org/10.4275/KSLIS.2019.53.2.049\n")
parts = extract.split_entries(sec)
ok(len(parts) == 8, f"8건으로 나뉨(실제 {len(parts)}건)")
ok(parts[1].startswith("Every Student Succeeds Act.") and parts[5].startswith("No Child Left Behind"),
   "연도 없는 미국 법률이 앞 항목에 붙지 않음")
ok(parts[2].startswith("International Federation") and "IFLA Repository" in parts[2],
   "주소로 끝난 줄 뒤의 긴 기관 저자는 새 항목")
ok(parts[6].endswith("Norwood, NJ: Ablex."), "접힌 발행지 줄('Norwood, NJ: Ablex.')은 계속줄")
ok(parts[7].endswith("KSLIS.2019.53.2.049"), "접힌 수록지 줄('한국문헌정보학회지, 53(2), …')은 계속줄")

print("[4] 기관 저자의 and, 웹 문서 유형")
e = rules.structure_entry("Association of College and Research Libraries (2016). Framework for Information Literacy "
                          "for Higher Education. ACRL. Available: https://www.ala.org/acrl/standards/ilframework")
ok(e["authors"] == ["Association of College and Research Libraries"], "기관 이름 속 and로 가르지 않음")
ok(formatter.format_entry(e) == ("Association of College and Research Libraries (2016). Framework for Information "
                                 "Literacy for Higher Education. ACRL. Available: https://www.ala.org/acrl/standards/ilframework"),
   "저자 속 Research를 학술지 단서로 읽지 않음 — Title Case와 Available: 유지")
e = rules.structure_entry("International Federation of Library Associations and Institutions & UNESCO (2022). "
                          "IFLA-UNESCO Public Library Manifesto 2022. IFLA Repository.")
ok(e["authors"] == ["International Federation of Library Associations and Institutions", "UNESCO"],
   "기관끼리는 &로만 나눔")
ok(rules.structure_entry("Callon, M., Courtial, J. P., Turner, W. A., & Bauin, S. (1983). From translations. "
                         "Social Science Information, 22(2), 191-235.")["authors"][3] == "Bauin, S",
   "개인 저자 나열은 종전대로")

print("[5] 본문 인용 ↔ 목록 — 제출본은 메모를 모두 잡고, 게재본은 아무것도 잡지 않는다")
REFS_BEFORE = [
    "International Federation of Library Associations and Institutions (2021). IFLA School Library Manifesto. IFLA.",
    "International Federation of Library Associations and Institutions & UNESCO (2022). IFLA-UNESCO Public Library Manifesto 2022. IFLA Repository.",
    "Association of College and Research Libraries (2016). Framework for Information Literacy for Higher Education. ACRL. Available: https://www.ala.org/acrl/standards/ilframework",
    "OECD (2013). OECD Skills Outlook 2013: First Results from the Survey of Adult Skills. Paris: OECD Publishing.",
    "OECD (2019). PISA 2018 Assessment and Analytical Framework. Paris: OECD Publishing.",
    "No Child Left Behind Act of 2001, Pub. L. No. 107-110 (2002).",
    "Every Student Succeeds Act, Pub. L. No. 114-95 (2015).",
]
REFS_AFTER = REFS_BEFORE[:5] + [
    "No Child Left Behind Act of 2001. Pub. L. No. 107-110. Available: https://www.govinfo.gov/app/details/PLAW-107publ110",
    "Every Student Succeeds Act. Pub. L. No. 114-95. Available: https://www.govinfo.gov/app/details/PLAW-114publ95",
    "도서관법. 법률 제21588호.",
    "독서문화진흥법. 법률 제21447호.",
]
COMMON = ("이 연구는 한국연구재단의 지원을 받았다(NRF-2026S1A5C4021634). 정보활용교육과정을 다룬 연구가 있다"
          "(정보활용교육과정, 학교도서관교육과정, 2022개정교육과정 등). 학교도서관과 공공도서관의 사명으로 제시하였다"
          "(IFLA, 2021; IFLA & UNESCO, 2022). 고등교육의 기준도 같다(Association of College and Research Libraries "
          "[ACRL], 2016). PISA의 독서 리터러시와 같은 구성 요소를 가진다(OECD, 2013; 2019). ")
BODY_BEFORE = COMMON + ("미국은 법으로 정하였다(No Child Left Behind Act of 2001, 2002). 2015년에도 이어졌다"
                        "(Every Student Succeeds Act, 2015). 공공도서관은 「도서관법」 제4조에 따른다. "
                        "「독서문화진흥법」은 독서를 정의하여(제2조) 둔다.")
BODY_AFTER = COMMON + ("미국은 법으로 정하였다(No Child Left Behind Act of 2001, Pub. L. No. 107-110). 2015년에도 "
                       "이어졌다(Every Student Succeeds Act, Pub. L. No. 114-95). 공공도서관은 작은도서관을 포함한다"
                       "(도서관법, 법률 제21588호). 독서문화진흥법(법률 제21447호)은 독서를 정의한다.")


def cc(body, refs):
    return crosscheck.cross_check(body, [rules.structure_entry(r) for r in refs])


before = cc(BODY_BEFORE, REFS_BEFORE)
missing = {c["name"] for c in before["cited_not_listed"]}
ok(missing == {"도서관법", "독서문화진흥법"}, f"메모 6, 7 — 목록에 없는 법령 두 건만(실제 {missing})")
forms = {c["name"]: c["year"] for c in before["law_cite_form"]}
ok(forms == {"No Child Left Behind Act of 2001": "2002", "Every Student Succeeds Act": "2015"},
   "메모 1, 3 — 법령을 연도로 인용한 두 곳")
ok(not before["listed_not_cited"], f"미인용 오보 없음(실제 {before['listed_not_cited']})")
after = cc(BODY_AFTER, REFS_AFTER)
ok(not after["cited_not_listed"] and not after["listed_not_cited"] and not after["law_cite_form"],
   f"게재본은 깨끗함(누락 {after['cited_not_listed']}, 미인용 {after['listed_not_cited']})")

# ---- 운영 서버 AI 경로에서 드러난 오판(2026-12-02 실측) — AI 응답을 흉내 낸 항목으로 고정
print("[6] AI 구조화 뒤처리, 로마자 저자 대조")
import aiengine  # noqa: E402
import verify_kr  # noqa: E402

acrl_raw = ("Association of College and Research Libraries (2016). Framework for Information Literacy for "
            "Higher Education. ACRL. Available: https://www.ala.org/acrl/standards/ilframework")
ai = rules.new_entry(acrl_raw)
ai.update(type="standard", lang="west", authors=["Association of College and Research Libraries"], year="2016",
          title="Framework for Information Literacy for Higher Education",
          url="https://www.ala.org/acrl/standards/ilframework")
aiengine.tidy_ai_entry(ai)
ok(ai["type"] == "web", f"규격 번호 없는 '표준'은 웹 문서로(실제 {ai['type']})")
ok(formatter.format_entry(ai) == acrl_raw, f"ACRL 서식 보존(실제 {formatter.format_entry(ai)})")
iso = rules.new_entry("ISO 15489-1:2016. Information and documentation — Records management.")
iso.update(type="standard")
ok(aiengine.tidy_ai_entry(iso)["type"] == "standard", "ISO 규격은 표준 유지")

kim = rules.new_entry("김혜진 (2026). 최단거리 네트워크를 활용한 리터러시 개념의 구조적 이동 분석. "
                      "한국문헌정보학회지, 60(1), 195-219.")
kim.update(type="journal", lang="ko", year="2026",
           notes=["발행년이 미래 시점(2026)에 해당하여 확인 필요", "면수 확인 필요"])
ok(aiengine.tidy_ai_entry(kim)["notes"] == ["면수 확인 필요"], f"올해 발행년의 '미래' 메모 삭제(실제 {kim['notes']})")
far = rules.new_entry("홍길동 (2999). 가상의 논문.")
far.update(year="2999", notes=["발행년이 미래 시점(2999)에 해당하여 확인 필요"])
ok(aiengine.tidy_ai_entry(far)["notes"], "정말 미래인 연도의 메모는 남김")

for raw, num, note in (("Every Student Succeeds Act, Pub. L. No. 114-95 (2015).", "Pub. L. No. 114-95",
                        "Pub. L. No. 114-95로 공법 번호 기재됨; 추가 서지사항 확인 필요"),
                       ("No Child Left Behind Act of 2001, Pub. L. No. 107-110 (2002).", "Pub. L. No. 107-110",
                        "Pub. L. No. 107-110으로 기재됨, 법령 공포 세부정보 확인 필요")):
    law = rules.new_entry(raw)
    law.update(type="law", lang="west", title=raw.split(",")[0], report_no=num, notes=[note])
    ok(not aiengine.tidy_ai_entry(law)["notes"], f"공포번호 있는 법령의 군더더기 메모 삭제({raw[:30]})")

ok(verify_kr._author_match("Lim, Jeong-Hoon", ["임정훈"]), "로마자 저자와 한글 레코드 저자는 판단 유보")
ok(not verify_kr._author_match("Smith, J.", ["Brown, A."]), "로마자끼리 다르면 여전히 불일치")
ok(not verify_kr._author_match("임정훈", ["김철수"]), "한글끼리 다르면 여전히 불일치")

# ---- 같은 호의 박현지, 박주현 (2026). 청소년의 공공도서관불안척도 개발에 관한 연구. 60(4), 599-.
#      편집위원회 교정본(조판 PDF)의 메모 13건 가운데 참고문헌과 본문 인용에 관한 것(2026-12-02 반영)
print("[7] 박현지, 박주현 — 본문 인용 꼴(공통기준 Ⅰ)")
P_REFS = [
    "박현영, 남태우 (2006). 도서관불안척도의 개발에 관한 연구. 한국문헌정보학회지, 40(3), 99-120.",
    "Fornell, C. & Larcker, D. F. (1981). Evaluating structural equation models with unobservable variables "
    "and measurement error. Journal of Marketing Research, 18(1), 39-50.",
    "IFLA (2008). Guidelines for Library Services for Young Adults (Rev. ed.).",
    "IFLA & UNESCO (2022). IFLA-UNESCO Public Library Manifesto 2022. Available: https://www.ifla.org/public-library-manifesto/",
    "Jan, S. U., Anwar, M. A., & Warraich, N. F. (2016). The relationship between emotional intelligence, library "
    "anxiety, and academic achievement. Journal of Librarianship and Information Science, 52(1), 237-248.",
    "Jiao, Q. G. & Onwuegbuzie, A. J. (1997). Antecedents of library anxiety. The Library Quarterly: Information, "
    "Community, Policy, 67(4), 372-389.",
    "Jiao, Q. G. & Onwuegbuzie, A. J. (1999b). Library Anxiety among international students. Paper presented at "
    "the Annual Meeting of the Mid-South Education Research Association, Alabama, US.",
]
P_BODY_BEFORE = ("공공도서관은 모든 사람을 위한 공간이다. IFLA & UNESCO(2022)도 균등한 접근을 강조하였다. "
                 "결과를 보인 연구(Jiao & Onwuegbuzie, 1997; Jan et al., 2016)도 있었다. 선행연구(Jiao & "
                 "Onwuegbuzie, 1997, 1999b; IFLA, 2008)가 있다. 유용한 박현영(2006)의 보고서 형식을 참고하였다. "
                 "판별타당도는 (Fornell & Laker, 1981)로 확인하였다. 척도는 (박현영, 남태우, 2006)을 따랐다.")
P_BODY_AFTER = ("공공도서관은 모든 사람을 위한 공간이다. IFLA와 UNESCO(2022)도 균등한 접근을 강조하였다. "
                "결과를 보인 연구(Jan et al., 2016; Jiao & Onwuegbuzie, 1997)도 있었다. 선행연구(IFLA, 2008; "
                "Jiao & Onwuegbuzie, 1997; 1999b)가 있다. 유용한 박현영과 남태우(2006)의 보고서 형식을 참고하였다. "
                "판별타당도는 (Fornell & Larcker, 1981)로 확인하였다. 척도는 (박현영, 남태우, 2006)을 따랐다.")
pb = cc(P_BODY_BEFORE, P_REFS)
kinds = {c["kind"] for c in pb["cite_form"]}
ok(kinds == {"narrative_and", "multi_author_order", "same_author_years"}, f"인용 꼴 세 가지(실제 {kinds})")
order = next(c for c in pb["cite_form"] if c["kind"] == "multi_author_order")
ok("(Jan et al., 2016; Jiao & Onwuegbuzie, 1997)" in order["note"], "배열순으로 고친 꼴을 보여 줌")
names = {c["name"] for c in pb["cited_not_listed"]}
ok(names == {"박현영", "Fornell & Laker"}, f"단독 인용과 공저자 철자(실제 {names})")
fl = next(c for c in pb["cited_not_listed"] if c["name"] == "Fornell & Laker")
ok("Larcker" in fl["note"] and fl["candidates"], "공저자 철자 — 목록의 Larcker를 함께 보여 줌")
pa = cc(P_BODY_AFTER, P_REFS)
ok(not pa["cite_form"] and not pa["cited_not_listed"], f"게재본 꼴은 깨끗함({pa['cite_form']}, {pa['cited_not_listed']})")
long_group = "(" + "; ".join(f"김{chr(0xAC00 + k)}영, 20{10 + k}" for k in range(14)) + "; Jan et al., 2016)"
ok(len(crosscheck.extract_citations(long_group)) == 15, "열네 건 넘게 이어진 복합 인용도 셈(괄호 안 600자까지)")
ok(crosscheck._split_cited_names("남\n영준 외")[0] == ["남영준"], "줄 끝에서 접힌 한글 이름을 잇는다")
names = {x["name"] for x in crosscheck.extract_citations("그리고 곽\n동철 외(2009)은 보았다. (Salton &\nMcGill, 1983)가 쓰인다.")}
ok(names == {"곽동철", "Salton"}, f"줄 끝에 성만 남은 서술 인용, '&' 뒤 줄바꿈(실제 {names})")

print("[8] 박현지, 박주현 — 목록 형식")


def fmt(raw, org="한국문헌정보학회"):
    return formatter.format_entry(rules.structure_entry(raw), org)


ok(fmt("서석봉 (2021). 고령자의 도서관불안요인과 재이용 의도에 관한 연구. 박사학위논문, 경기대학교 대학원 문헌정보학과.")
   .endswith("박사학위논문, 경기대학교."), "학위수여기관은 대학 이름까지(공통기준 4)(1))")
ok(formatter.thesis_institution("KDI국제정책대학원") == "KDI국제정책대학원", "독립 대학원은 그대로")
ok(fmt("Jiao, Q. G. & Onwuegbuzie, A. J. (1996). Library anxiety: characteristics of 'at-risk' college students. "
       "Library & Information Science Research. 18(2), 151-163.").endswith("Library & Information Science Research, 18(2), 151-163."),
   "간행물명 뒤 마침표를 쉼표로")
ok("The Library Quarterly: Information, Community, Policy, 67(4), 372-389." in fmt(P_REFS[5]), "쉼표 든 학술지명 유지")
ok("important? Library Review" in fmt("Jiao, Q. G. & Onwuegbuzie, A. J. (1999a). Is library anxiety important? "
                                     "Library Review, 48(6), 278-282."), "물음표 뒤 마침표 없음")
ok("Paper presented at the Annual" in fmt(P_REFS[6]), "'Paper presented at'을 Title Case로 올리지 않음")
ok(fmt("Onwuegbuzie, A. J., Jiao, Q. G., & Bostick, S. L. (2004). Library Anxiety: Theory, Research, and Applications. "
       "Lanham, MD: Scarecrow Press.").startswith("Onwuegbuzie, A. J., Jiao, Q. G., & Bostick, S. L. (2004). Library Anxiety: Theory"),
   "서명 속 Research로 학술지로 보지 않음 — 단행본 Title Case 유지")
chap = ("Doris, K. A., Provata, P. A., & Vraimaki, E. (2017). Assessing library anxiety in undergraduate students using "
        "the Greek Library Anxiety Scale (G-LAS). In: Kavoura, A., Sakas, D., Tomaras, P. (eds), Strategic Innovative "
        "Marketing. Springer.")
ok(fmt(chap) == chap, f"편집서의 장 — 제목을 두 번 찍지 않고 장 제목 대소문자 유지(실제 {fmt(chap)})")
ok(fmt(P_REFS[3]) == P_REFS[3], f"'IFLA & UNESCO'를 두 기관으로, 제목 속 2022 유지(실제 {fmt(P_REFS[3])})")
kim = ("Kim, Bo-il (2021). A study on library anxiety of public library users. Journal of the Korean Society for "
       "Library and Information Science, 55(4), 23-43.")
ok(fmt(kim) == kim, "60자 넘는 학술지명을 자르지 않음('Journ. Al of …' 방지)")
web_ko = "책과사회연구소 (2024). 청소년이 가고 싶은 도서관: 청소년의 공공도서관 이용실태 및 수요 조사. 출처: https://see-art.org/research-insight/"
ok(fmt(web_ko) == web_ko, "원고의 '출처:' 유지")
lee = ("Lee, S. A. (2014). Beyond books, nooks, and dirty looks: the history and evolution of library services to teens "
       "in the United States. The Journal of Research on Libraries and Young Adults. Available: https://www.yalsa.ala.org/jrlya/")
ok(fmt(lee).endswith("Young Adults. Available: https://www.yalsa.ala.org/jrlya/"), "온라인 학술지 논문의 'Available:' 유지")
ents = [rules.structure_entry(r) for r in P_REFS[4:7]]
formatter.lower_common_title_words(ents)
ok(ents[2]["title"] == "Library anxiety among international students", f"목록의 쓰임새로 일반어 소문자(실제 {ents[2]['title']})")
greek = rules.structure_entry("Kim, A. (2020). Using the Greek Library Anxiety Scale (G-LAS) in library anxiety. "
                              "Library Review, 1(2), 3-4.")
formatter.lower_common_title_words([greek] + ents)
ok("Greek Library Anxiety Scale (G-LAS)" in greek["title"], "괄호 약어가 붙은 고유명은 그대로")

print("[9] 박현지, 박주현 — 조판 PDF 추출과 항목 분리")
import parsing  # noqa: E402
ok(parsing._hangul_spaces_lost("공공도서관이용자의도서관불안에관한연구" * 5), "한글 띄어쓰기를 잃은 쪽을 알아봄")
ok(not parsing._hangul_spaces_lost("공공도서관 이용자의 도서관불안에 관한 연구 " * 5), "보통 쪽은 그대로")
heads = parsing._strip_running_heads(
    ["한국문헌정보학회지 제60권 제4호 2026\n가\n나\n다\n라\n마\n600"] * 2
    + ["한국문헌정보학회지제60권제4호2026\n가\n나\n다\n라\n마\n602"] * 2)
ok(all("학회지" not in p for p in heads), "띄어쓰기가 다른 머리글도 같은 머리글로 지움")
sec = ("Shoham, S. & Mizrachi, D. (2001). Library anxiety among undergraduates. The Journal of Academic "
       "Librarianship, 27(4), 305-319.\nhttps://doi.org/10.1016/S0099-1333(01)00216-6\nŚwigoń, M. (2011). Library "
       "anxiety among Polish students. Library & Information Science Research, 33(2), 144-150.\n"
       "Lee, S. A. (2014). Beyond books. Young Adults. Available: https://www.yalsa.ala.org/jrlya/2014/05/the-histor\n"
       "y-and-evolution/")
parts = extract.split_entries(sec)
ok(len(parts) == 3 and parts[1].startswith("Świgoń"), f"라틴 확장 글자 성도 새 항목(실제 {len(parts)}건)")
ok(parts[2].endswith("the-history-and-evolution/"), "줄 끝에서 접힌 주소를 띄우지 않고 잇는다")
ok(extract._is_conv_heading_line("• 국문 참고자료의 영어 표기"), "'국문 참고자료의 영어 표기' 표제")
ok(main._author_spell_note({"lang": "west", "authors": ["Dioris, K. A."]},
                           {"authors": ["Doris, Konstantinos-Anastasios"], "source": "Crossref"}),
   "저자 철자 확인 비고(Dioris ↔ Doris)")
ok(not main._author_spell_note({"lang": "west", "authors": ["Smith, J."]},
                               {"authors": ["Brown, A."], "source": "Crossref"}), "전혀 다른 이름은 철자 비고 아님")

print(f"\n전체 {_PASS}건 통과")
