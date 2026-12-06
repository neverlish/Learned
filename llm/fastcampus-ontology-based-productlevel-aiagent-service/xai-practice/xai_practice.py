#!/usr/bin/env python3
"""설명 가능한 AI (XAI) 실습 데모 --- 쉘에서 직접 실행.

reasoning-practice 가 만든 ``data/abox_inferred.ttl`` (SWRL 14 룰 결과 포함) 과
synergy-practice 가 시드한 ``data/tiny_mall.db`` (90 행 reviews) 를 그대로
가져와 \"근거 추적\" 도구로 재활용하는 다섯 문제를 한꺼번에 또는 한 단계씩
살펴봅니다.

사용법::

    .venv/bin/python xai_practice.py              # X1~X5 전체 실행
    .venv/bin/python xai_practice.py --pause      # 단계마다 ENTER 대기 (강의용)
    .venv/bin/python xai_practice.py --steps 1,3  # 특정 문제만
    .venv/bin/python xai_practice.py --list       # 문제 목록만 보기

사전 요구사항::

    .venv/bin/pip install -r requirements.txt
    # data/abox_inferred.ttl, data/tiny_mall.db 가 이미 복사되어 있어야 합니다.
"""

from __future__ import annotations

import argparse
import sys

from helpers import (
    PERSONA_RULES,
    counterfactual_price,
    explain_high_rated,
    explain_persona_match,
    explain_student_friendly,
    load_graph,
    open_db,
    pretty_sparql,
    print_table,
    product_meta,
    run_sparql,
    trace_path,
)


# --------------------------- 출력 유틸 ---------------------------


def banner(title: str) -> None:
    bar = "=" * 72
    print(f"\n{bar}\n  {title}\n{bar}")


def wait_user(enabled: bool) -> None:
    if not enabled:
        return
    try:
        input("\n  ⏎  ENTER to continue ...")
    except (EOFError, KeyboardInterrupt):
        sys.exit(0)


def _format_price(price) -> str:
    if price is None:
        return "(없음)"
    return f"{price:,.0f}원"


# --------------------------- X1 ~ X5 ---------------------------


def step_1_explain_high_rated(g, conn):
    banner("X1. HighRated 분류 근거 (Provenance) --- 어떤 리뷰?")
    print(
        "\n어떤 리뷰가 분류 결정의 트리거가 되었는지 그대로 추출합니다."
    )
    print(
        "SWRL 룰: Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s)"
    )
    print(
        "          ^ swrlb:greaterThanOrEqual(?s, 4) -> HighRated(?p)"
    )
    print(
        "이 룰의 (?r, ?s) 바인딩이 곧 \"분류 근거\" 입니다.\n"
    )

    target = 1
    meta = product_meta(g, target)
    print(f"대상 상품: product/{target} ({meta['name']})")
    print(f"  - 분류: HighRated={meta['high_rated']}  "
          f"BudgetFriendly={meta['budget_friendly']}  StudentFriendly={meta['student_friendly']}")
    print(f"  - 가격: {_format_price(meta['price'])}\n")

    pretty_sparql(
        """
        PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

        SELECT ?r ?rating ?comment WHERE {
          <product/1> mall:hasReview ?r .
          ?r mall:hasRating ?rating .
          OPTIONAL { ?r mall:hasComment ?comment }
          FILTER(?rating >= 4)
        }
        """
    )

    evidence = explain_high_rated(g, target)
    if not evidence:
        print("  (해당 상품의 평점 4점 이상 리뷰가 없습니다.)")
        return evidence

    print(f"\nproduct/{target} HighRated 분류 근거:")
    for r in evidence:
        comment = r["comment"] or ""
        if len(comment) > 28:
            comment = comment[:28] + "..."
        print(f"  - {r['review']} → 평점 {r['rating']}점  | {comment}")

    print(
        f"\n  → {len(evidence)}건의 리뷰가 평점 4점 이상으로 분류 트리거가 되었습니다."
    )
    print(
        "  -> 인사이트: 결론 한 줄을 \"왜?\" 로 묻기만 하면 트리플이 그대로 답합니다."
    )
    return evidence


def step_2_explain_student_friendly(g, conn):
    banner("X2. StudentFriendly 추천 근거 --- HighRated ∩ BudgetFriendly 동시 만족")
    print(
        "\nSWRL 룰: StudentFriendly ← HighRated ∧ BudgetFriendly (룰 체이닝)"
    )
    print(
        "각 조건의 만족 증거를 합쳐 \"두 조건 동시 만족\" 을 시각화합니다.\n"
    )

    # StudentFriendly 인스턴스 중에서 후보를 자동 선택합니다.
    # abox_inferred.ttl 에는 StudentFriendly 트리플이 이미 박혀 있으므로
    # 그 인스턴스 중 가격 노이즈 (< 10,000원) 가 아닌 첫 상품을 사용합니다.
    from helpers import MALL
    from rdflib import RDF
    sf_ids = sorted(
        int(str(s).rsplit("/", 1)[-1])
        for s, _, _ in g.triples((None, RDF.type, MALL.StudentFriendly))
        if str(s).rsplit("/", 1)[-1].isdigit()
    )
    # 가격이 비현실적으로 낮은 (< 10,000원, 데이터 노이즈) 상품은 건너뜁니다
    candidates = [
        pid for pid in sf_ids
        if (product_meta(g, pid).get("price") or 0) >= 10_000
    ]
    target = candidates[0] if candidates else (sf_ids[0] if sf_ids else 4)
    print(f"  - StudentFriendly 후보: {len(candidates)}건")
    print(f"  - 자동 선택: product/{target}\n")

    explanation = explain_student_friendly(g, conn, target)
    print(f"대상 상품: {explanation['product']} ({explanation['name']})")
    print(f"  - 가격: {_format_price(explanation['price'])}\n")

    print("[조건 1] HighRated")
    hr = explanation["high_rated"]
    print(f"  - 룰 : {hr['rule']}")
    print(f"  - 충족 여부: {'✓' if hr['satisfied'] else '✗'}")
    print(f"  - 근거 리뷰 수: {len(hr['reviews'])}건  "
          f"(DB 평균 평점 {hr['db_avg_rating']}, 리뷰 {hr['db_review_count']}건)")
    for r in hr["reviews"][:3]:
        print(f"      · {r['review']} → {r['rating']}점")

    print("\n[조건 2] BudgetFriendly")
    bf = explanation["budget_friendly"]
    print(f"  - 룰 : {bf['rule']}")
    print(f"  - 충족 여부: {'✓' if bf['satisfied'] else '✗'}")
    print(
        f"  - 근거: 가격 {_format_price(bf['price'])} ≤ {bf['threshold']:,}원 임계값"
    )

    print("\n[결론]")
    print(f"  - {explanation['conclusion']}")
    print(
        "\n  -> 인사이트: 복합 분류는 각 하위 조건의 근거를 합집합으로 보이면 됩니다."
    )
    return explanation


def step_3_explain_persona_match(g, conn):
    banner("X3. 페르소나 매칭 근거 --- 조건별 체크리스트")
    print(
        "\n페르소나는 (카테고리, 최대 가격, 최소 평점) 세 조건의 조합입니다."
    )
    print(
        "각 조건을 ✓/✗ 로 표시하면 \"왜 이 상품이 학생용인가\" 가 한눈에 보입니다.\n"
    )

    print("등록된 페르소나:")
    for key, rule in PERSONA_RULES.items():
        max_p = (
            f"가격 ≤ {rule['max_price']:,}원" if rule["max_price"] else "가격 제한 없음"
        )
        print(f"  - {key:<4} : 카테고리={rule['category']}, {max_p}, 평점 ≥ {rule['min_rating']}")

    candidates = [(4, "학생"), (1, "전문가"), (50, "선물")]
    results = []
    for p_id, persona in candidates:
        explanation = explain_persona_match(g, conn, p_id, persona)
        results.append(explanation)

        print(
            f"\n[{persona}] product/{p_id} ({explanation['name']}) "
            f"→ {'매칭' if explanation['matched'] else '미매칭'}"
        )
        for c in explanation["checks"]:
            mark = "✓" if c["ok"] else "✗"
            print(f"  {mark} {c['항목']:<22}  | {c['detail']}")
        print(f"  결론: {explanation['conclusion']}")

    matched_n = sum(1 for r in results if r["matched"])
    print(
        f"\n  -> 인사이트: 체크리스트 형태가 직관적이며, "
        f"{matched_n}/{len(results)}건이 페르소나 모든 조건을 충족했습니다."
    )
    return results


def step_4_trace_path(g, conn):
    banner("X4. 그래프 경로 설명 --- 두 상품 사이 관계 사슬")
    print(
        "\n\"왜 product/1 과 product/2 가 같이 추천 후보인가?\" 를"
    )
    print(
        "두 노드 사이의 관계 경로 (BFS) 로 답합니다.\n"
    )

    # 같은 카테고리 (노트북) 인 두 상품 IRI
    a = "mall:product/1"
    b = "mall:product/3"

    print(f"출발: {a} (Apple M2 Pro)")
    print(f"도착: {b}\n")

    path = trace_path(g, a, b, max_depth=3)
    if not path:
        print("  (경로를 찾지 못했습니다.)")
        return path

    print("발견된 경로 (각 단계 = predicate · target):")
    print(f"  [출발] {a}")
    for i, step in enumerate(path, start=1):
        pred, tgt, direction = step
        arrow = "→" if direction == "→" else "←"
        print(f"     {arrow} ({pred})  ── {tgt}")

    print(
        f"\n  → 경로 길이 {len(path)} hop. "
        "공유 노드 (예: 같은 카테고리) 가 곧 \"두 상품의 관계\" 의 정체입니다."
    )

    # 추가 SPARQL 사례: 같은 카테고리 매개체 직접 노출
    pretty_sparql(
        """
        PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

        SELECT ?cname WHERE {
          <product/1> mall:belongsToCategory ?c .
          <product/3> mall:belongsToCategory ?c .
          ?c mall:hasCategoryName ?cname .
        }
        """
    )
    rows = run_sparql(
        g,
        """
        PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

        SELECT ?cname WHERE {
          <https://fastcampus.co.kr/data_online_ontology2/product/1> mall:belongsToCategory ?c .
          <https://fastcampus.co.kr/data_online_ontology2/product/3> mall:belongsToCategory ?c .
          ?c mall:hasCategoryName ?cname .
        }
        """,
    )
    print_table(rows)
    print(
        "\n  -> 인사이트: BFS 한 번이면 \"같은 카테고리\", "
        "\"같은 추천 사용자\" 같은 공유 매개체가 자동으로 드러납니다."
    )
    return path


def step_5_counterfactual(g, conn):
    banner("X5. 반사실 시뮬레이션 --- 가격을 바꾸면 분류는 어떻게 변하는가")
    print(
        "\n현재 StudentFriendly 이 아닌 상품의 가격을 가상 변경한 뒤"
    )
    print(
        "분류 결과가 어떻게 변하는지 추적합니다. 원본 그래프는 변경하지 않습니다.\n"
    )

    target = 1  # product/1 = Apple M2 Pro = 1,098,000 원
    new_price = 999_000

    meta = product_meta(g, target)
    print(f"대상 상품: product/{target} ({meta['name']})")
    print(
        f"  - 현재 가격: {_format_price(meta['price'])}, "
        f"BudgetFriendly={meta['budget_friendly']}, StudentFriendly={meta['student_friendly']}\n"
    )

    cf = counterfactual_price(g, target, new_price)
    before = cf["original"]
    after = cf["counterfactual"]

    print("[변경 전]")
    print(
        f"  가격 {_format_price(before['price'])}  "
        f"HighRated={before['high_rated']}  "
        f"BudgetFriendly={before['budget_friendly']}  "
        f"StudentFriendly={before['student_friendly']}"
    )
    print(f"\n[변경 후 (반사실: 가격 → {new_price:,}원)]")
    print(
        f"  가격 {_format_price(after['price'])}  "
        f"HighRated={after['high_rated']}  "
        f"BudgetFriendly={after['budget_friendly']}  "
        f"StudentFriendly={after['student_friendly']}"
    )

    print("\n[변화 추적]")
    if cf["flipped"]:
        print(
            "  ✓ StudentFriendly 분류가 변화했습니다. "
            f"가격 변동 {cf['delta_price']:,.0f}원 으로 임계값을 넘었습니다."
        )
    else:
        print(
            "  - StudentFriendly 분류는 그대로입니다. "
            "다른 변수 (평점) 가 추가로 필요합니다."
        )

    print(
        "\n  -> 인사이트: \"왜 안 되는지\" 와 \"어떻게 바꾸면 되는지\" 를 동시에 알려줍니다."
    )
    return cf


# --------------------------- 실행기 ---------------------------


STEPS = [
    ("X1. HighRated 분류 근거 (Provenance)", step_1_explain_high_rated),
    ("X2. StudentFriendly 추천 근거 (Justification)", step_2_explain_student_friendly),
    ("X3. 페르소나 매칭 근거 (Checklist)", step_3_explain_persona_match),
    ("X4. 그래프 경로 설명 (Path)", step_4_trace_path),
    ("X5. 반사실 시뮬레이션 (Counterfactual)", step_5_counterfactual),
]


def parse_steps(spec: str) -> list[int]:
    if spec == "all":
        return list(range(1, len(STEPS) + 1))
    out = []
    for token in spec.split(","):
        token = token.strip()
        if not token:
            continue
        out.append(int(token))
    return sorted(set(out))


def list_steps() -> None:
    print("사용 가능한 문제:")
    for i, (name, _) in enumerate(STEPS, start=1):
        print(f"  {i}. {name}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="설명 가능한 AI (XAI) 실습 데모 (쉘 실행용)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument(
        "--steps",
        default="all",
        help="실행 문제: 'all' 또는 콤마 구분 (예: 1,3,5)",
    )
    ap.add_argument(
        "--pause",
        action="store_true",
        help="단계마다 ENTER 입력을 기다림 (강의 시연용)",
    )
    ap.add_argument(
        "--list",
        action="store_true",
        help="문제 목록만 출력하고 종료",
    )
    args = ap.parse_args()

    if args.list:
        list_steps()
        return

    selected = parse_steps(args.steps)

    banner("환경 설정 + 추론 ABox + DB 로드")
    try:
        g = load_graph()
        conn = open_db()
    except FileNotFoundError as e:
        print(f"✗ {e}", file=sys.stderr)
        sys.exit(1)

    n_triples = len(g)
    cur = conn.execute("SELECT COUNT(*) FROM reviews")
    n_reviews = int(cur.fetchone()[0])
    print(f"\U0001F4C1 데이터 로드 완료")
    print(f"  - ABox 트리플 수    : {n_triples:,}")
    print(f"  - DB reviews 행수   : {n_reviews:,}")
    print(f"  - Java              : 불필요 (rdflib pure-python)")
    if n_reviews == 0:
        print("\n  ⚠️  reviews 테이블이 비어 있습니다. data/tiny_mall.db 가 시드된")
        print("      synergy-practice 의 복사본인지 확인하세요.")
        sys.exit(1)
    wait_user(args.pause)

    try:
        for n in selected:
            if 1 <= n <= len(STEPS):
                _, fn = STEPS[n - 1]
                fn(g, conn)
                wait_user(args.pause)
            else:
                print(f"⚠️  알 수 없는 문제: {n}")
    finally:
        conn.close()

    print("\n✅ 실습 종료")


if __name__ == "__main__":
    main()
