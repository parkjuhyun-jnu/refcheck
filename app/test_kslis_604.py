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

print(f"\n전체 {_PASS}건 통과")
