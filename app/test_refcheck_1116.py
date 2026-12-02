# -*- coding: utf-8 -*-
"""2026-11-16 신고 다섯 건 회귀 테스트(네트워크 불필요).

문헌정보학 리터러시 지적구조 논문(38건) 검증에서 나온 지적:
 [1] 미국 연방법률에 한국 법령 규칙(연도 삭제)이 적용됨 — 2026-12-02 편집위원회 결정으로 뒤집음(연도 삭제가 맞음)
 [2] 보고서 유형만 발행지가 빠짐(OECD 'Paris:')
 [3] 기관 기준 문서·선언문 제목을 문장식으로 낮춤
 [4] KCI 등록 영문 표기가 공저자끼리 뒤바뀌어 표시됨
 [5] 자동 접속 차단(403 등)을 '링크 오류'로 표시함
실행: python app/test_refcheck_1116.py
"""
import sys
from pathlib import Path

import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).parent))

import formatter  # noqa: E402
import rules  # noqa: E402
import verify  # noqa: E402
import main  # noqa: E402

_PASS = 0


def ok(cond, label):
    global _PASS
    assert cond, f"실패: {label}"
    _PASS += 1
    print(f"  ✓ {label}")


print("[1] 외국 법률도 '법령명. 공포번호.' — 2026-12-02 뒤집음")
# 11-16 신고를 받아 외국 법률은 연도를 남기게 했으나, 같은 논문의 게재 과정에서 한국문헌정보학회
# 편집위원회가 'Every Student Succeeds Act. Pub. L. No. 114-95.'로 고치라고 하였다(공통기준 예시와 같음).
# 자세한 회귀 테스트는 test_kslis_604.py.
essa = rules.structure_entry("Every Student Succeeds Act, Pub. L. No. 114-95 (2015).")
ok(essa["type"] == "law", "Pub. L. No. → 법령 유형")
ok(formatter.format_entry(essa) == "Every Student Succeeds Act. Pub. L. No. 114-95.",
   "ESSA → 법령명. 공포번호.(연도 삭제)")
nclb = {**rules.new_entry("No Child Left Behind Act of 2001, Pub. L. No. 107-110 (2002)."),
        "type": "law", "lang": "west", "title": "No Child Left Behind Act of 2001",
        "report_no": "Pub. L. No. 107-110", "year": "2002"}
ok(formatter.format_entry(nclb) == "No Child Left Behind Act of 2001. Pub. L. No. 107-110.",
   "AI 구조화 꼴(NCLB)도 같은 꼴")
kr = rules.structure_entry("도서관법. 법률 제19592호.")
ok(formatter.format_entry(kr) == "도서관법. 법률 제19592호.", "한국 법령은 종전대로 연도 없음")
conv = {**rules.new_entry("Library Act. Act No. 19592."), "type": "law", "lang": "west",
        "title": "Library Act", "report_no": "Act No. 19592"}
ok(not formatter.is_foreign_law(conv), "한국 법령의 영문 변환(Act No.)은 외국 법률이 아님")
tip = {"rule": "법령은 연도 없이 '법령명. 공포번호.'", "topic": "법령", "label": ""}
ok(main._tip_applies(tip, {"type": "law", "raw": essa["raw"], "group": "서양문헌",
                           "entry": {"lang": "west"}}), "연도 붙은 미국 법률에는 법령 작성 제안을 붙임")
ok(not main._tip_applies(tip, {"type": "law", "raw": kr["raw"], "group": "국내문헌",
                               "entry": {"lang": "ko"}}), "이미 규칙대로 쓴 법령에는 붙이지 않음")

print("[2] 보고서도 발행지를 남긴다")
oecd = {**rules.new_entry(""), "type": "report", "lang": "west", "authors": ["OECD"], "year": "2019",
        "title": "PISA 2018 Results (Volume I): What Students Know and Can Do",
        "place": "Paris", "publisher": "OECD Publishing"}
ok("Paris: OECD Publishing." in formatter.format_entry(oecd), "OECD 보고서 'Paris: OECD Publishing.'")
oecd2 = {**oecd, "place": ""}
ok(formatter.format_entry(oecd2).endswith("OECD Publishing."), "발행지가 없으면 발행처만")

print("[3] 기관 기준 문서·선언문은 Title Case")
acrl = {**rules.new_entry(""), "type": "web", "lang": "west", "year": "2016",
        "authors": ["Association of College and Research Libraries"],
        "title": "Framework for Information Literacy for Higher Education",
        "url": "https://www.ala.org/acrl/standards/ilframework"}
ok("Framework for Information Literacy for Higher Education." in formatter.format_entry(acrl),
   "ACRL Framework 제목 유지")
ifla = {**acrl, "authors": ["IFLA", "UNESCO"], "year": "2022",
        "title": "IFLA-UNESCO Public Library Manifesto 2022"}
ok("IFLA-UNESCO Public Library Manifesto 2022." in formatter.format_entry(ifla), "IFLA-UNESCO Manifesto 제목 유지")
blog = {**acrl, "authors": ["McCombes, S."], "title": "How To Write A Literature Review Framework Guide"}
ok("How to write a literature review framework guide." in formatter.format_entry(blog),
   "개인 저자의 웹 글은 종전대로 문장식")
plain = {**acrl, "title": "Information Literacy In The Digital Age For Students"}
ok("Information literacy in the digital age for students." in formatter.format_entry(plain),
   "기준 문서가 아닌 기관 웹 글은 문장식")

print("[4] 등록 영문 표기는 성씨로 짝짓는다")
cands = ["Lee, Jae-Yun", "Kim, Heejung", "Moon, Ju-Young"]   # 등록 순서가 원고(이재윤·문주영·김희정)와 다름
ok(main._align_en_name("문주영", 1, cands) == "Moon, Ju-Young", "문주영 ← Moon (자리 1이 Kim이어도)")
ok(main._align_en_name("김희정", 2, cands) == "Kim, Heejung", "김희정 ← Kim")
ok(main._align_en_name("이재윤", 0, cands) == "Lee, Jae-Yun", "같은 자리·같은 성은 그대로")
ok(main._align_en_name("문주영", 1, ["Lee, Jae-Yun", "Kim, Heejung"]) == "", "맞는 성이 없으면 표시하지 않음")
ok(main._align_en_name("빙빙", 0, ["Bing, Bing"]) == "Bing, Bing", "모르는 성씨는 자리로 짝짓기")

print("[5] 접속 차단과 문서 없음을 나눈다")


def _client(status):
    return httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(status)))


ok(verify._check_url(_client(200), "https://x.org/a")[0] == "ok", "200 → 정상")
ok(verify._check_url(_client(403), "https://www.ala.org/acrl/standards/ilframework")[0] == "blocked",
   "403 → 접속 차단")
ok(verify._check_url(_client(429), "https://x.org/a")[0] == "blocked", "429 → 접속 차단")
st, det = verify._check_url(_client(404), "https://x.org/a")
ok(st == "dead" and "문서 없음" in det, "404 → 문서 없음")
ok(verify._link_status("blocked") == "link_blocked" and verify._link_status("dead") == "link_dead",
   "상태 이름 link_blocked / link_dead")

print(f"\n모두 통과: {_PASS}건")
