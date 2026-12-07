# -*- coding: utf-8 -*-
"""참고문헌 건전성 리포트의 최신성과 편향 시험 — main._health_report.

카피킬러 '출처 표기법 검사'(2026-12-07 분석)의 최신성 위험(발행 후 10년 이상)과
저널, 저자 편향(한 저자나 학술지가 40% 초과)을 refcheck 건전성 리포트에 넣은 것.
실행: python app/test_health.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main  # noqa: E402

ok = fail = 0


def check(label, got, want):
    global ok, fail
    if got == want:
        ok += 1
    else:
        fail += 1
        print(f"✗ {label}\n   기대 {want!r}\n   실제 {got!r}")


Y = time.localtime().tm_year


def J(authors, year, container="Journal of Documentation", title="t"):
    return {"type": "journal", "lang": "west", "authors": authors, "year": str(year),
            "title": title + str(year) + str(authors), "container": container,
            "raw": f"{authors[0]} ({year}). {title}. {container}."}


print("[1] 저자 열쇠")
check("성 + 머리글자와 전체 이름은 같은 저자", main._author_key("Wilson, T. D."), main._author_key("Wilson, Tom"))
check("머리글자 + 성", main._author_key("T. D. Wilson"), main._author_key("Wilson, T."))
check("같은 성 다른 이름은 다른 저자", main._author_key("Kim, J.") != main._author_key("Kim, S."), True)
check("국문 이름", main._author_key("박 주현"), main._author_key("박주현"))
check("et al.은 세지 않음", main._author_key("et al."), "")

print("[2] 최신성")
ents = [J(["A, B."], Y - 12), J(["C, D."], Y - 10), J(["E, F."], Y - 9), J(["G, H."], Y)]
hl = main._health_report(ents, "")
check("10년 넘은 문헌 수(경계 포함)", hl["old_count"], 2)
check("오래된 순", [o["year"] for o in hl["old_items"]], [Y - 12, Y - 10])

print("[3] 편향")
ents = [J(["Wilson, T. D."], Y - i) for i in range(3)] + [J(["Other, A."], Y), J(["Third, B."], Y)]
hl = main._health_report(ents, "")
check("한 저자 3/5(60%)는 저자 편향", [(b["kind"], b["count"]) for b in hl["bias"] if b["kind"] == "저자"],
      [("저자", 3)])
check("한 학술지 5/5는 학술지 편향", [b["kind"] for b in hl["bias"]].count("학술지"), 1)
check("자주 인용된 저자 맨 앞", hl["top_authors"][0]["count"], 3)
ents2 = ents + [{"type": "book", "authors": ["Z, Z."], "year": str(Y), "title": "b", "raw": "b"}] * 5
check("학술지 비율은 전체 문헌 기준", main._health_report(ents2, "")["top_journals"][0]["share"], 0.5)
ents = [J(["Wilson, T. D."], Y - i, container=f"J{i}") for i in range(3)] + \
       [J([f"X{i}, A."], Y, container=f"K{i}") for i in range(5)]
hl = main._health_report(ents, "")
check("3/8(38%)은 편향 아님", hl["bias"], [])
ents = [J(["Wilson, T."], Y), J(["Wilson, T."], Y - 1), J(["Other, A."], Y)]
check("목록 5건 미만이면 따지지 않음", main._health_report(ents, "")["bias"], [])

print(f"\n통과 {ok} / 실패 {fail}")
sys.exit(1 if fail else 0)
