#!/usr/bin/env python3
"""SQL × SPARQL 시너지 실습 데모 --- 쉘에서 직접 실행.

리뷰는 SQLite, 상품·카테고리는 rdflib Graph 에 분담된 상태로 두고
다섯 가지 결합 패턴을 한꺼번에 또는 한 단계씩 살펴봅니다.

사용법::

    .venv/bin/python synergy_practice.py              # S1~S5 전체 실행
    .venv/bin/python synergy_practice.py --pause      # 단계마다 ENTER 대기 (강의용)
    .venv/bin/python synergy_practice.py --steps 1,3  # 특정 문제만
    .venv/bin/python synergy_practice.py --list       # 문제 목록만 보기

사전 요구사항::

    .venv/bin/pip install -r requirements.txt
    .venv/bin/python seed_reviews.py    # data/tiny_mall.db 의 reviews 시드
"""

from __future__ import annotations

import argparse
import sys

from helpers import (
    load_graph,
    materialize_reviews,
    open_db,
    pretty_sparql,
    pretty_sql,
    print_table,
    run_sparql,
    run_sql,
    sparql_with_values,
    sql_with_in,
)


# --------------------------- S1 ~ S5 SQL/SPARQL 문자열 ---------------------------
# 학습자가 코드보다 SQL/SPARQL 문자열에 집중할 수 있도록 모듈 상단에 모아둡니다.

SQL_S1_AVG_RATING = """
SELECT product_id,
       ROUND(AVG(rating), 2) AS avg_rating,
       COUNT(*) AS n_reviews
FROM reviews
GROUP BY product_id
HAVING AVG(rating) >= 4.0
ORDER BY avg_rating DESC, n_reviews DESC
LIMIT 15
"""

SPARQL_S2_LAPTOP = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?p ?name ?price WHERE {
  ?p a mall:Electronics ;
     mall:hasName ?name ;
     mall:hasPrice ?price ;
     mall:belongsToCategory ?c .
  ?c mall:hasCategoryName ?cname .
  FILTER(STR(?cname) = "노트북")
}
ORDER BY ?price
LIMIT 15
"""

SQL_S3_HIGH_RATED_IDS = """
SELECT product_id
FROM reviews
GROUP BY product_id
HAVING AVG(rating) >= 4.0
LIMIT 30
"""

SPARQL_S3_VALUES_TEMPLATE = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?p ?name ?price ?cname WHERE {
  VALUES ?p { %VALUES% }
  ?p mall:hasName ?name ;
     mall:hasPrice ?price ;
     mall:belongsToCategory ?c .
  ?c mall:hasCategoryName ?cname .
}
ORDER BY ?price
"""

SPARQL_S4_LAPTOP_IRIS = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?p WHERE {
  ?p a mall:Electronics ;
     mall:belongsToCategory ?c .
  ?c mall:hasCategoryName ?cname .
  FILTER(STR(?cname) = "노트북")
}
"""

SQL_S4_IN_TEMPLATE = """
SELECT product_id,
       ROUND(AVG(rating), 2) AS avg_rating,
       COUNT(*) AS n_reviews
FROM reviews
WHERE product_id IN (%IN%)
GROUP BY product_id
ORDER BY avg_rating DESC, n_reviews DESC
"""

SPARQL_S5_LAPTOP_BUDGET = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?p ?name ?price WHERE {
  ?p a mall:Electronics ;
     mall:hasName ?name ;
     mall:hasPrice ?price ;
     mall:belongsToCategory ?c .
  ?c mall:hasCategoryName ?cname .
  FILTER(STR(?cname) = "노트북")
  FILTER(?price < 1000000)
}
ORDER BY ?price
"""

SQL_S5_GOOD_RATED_TEMPLATE = """
SELECT product_id,
       ROUND(AVG(rating), 2) AS avg_rating,
       COUNT(*) AS n_reviews
FROM reviews
WHERE product_id IN (%IN%)
GROUP BY product_id
HAVING AVG(rating) >= 4.0
ORDER BY avg_rating DESC
"""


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


def _iri_to_int(qname_or_iri: str) -> int:
    """``mall:product/3``, full IRI, 또는 ``ns1:3`` qname 에서 끝 정수만 추출합니다.

    rdflib namespace_manager 가 product IRI 를 ``ns1:<id>`` 형태로 줄이는
    경우가 있으므로 ``/`` 와 ``:`` 둘 다 분리자로 시도합니다.
    """
    s = str(qname_or_iri)
    last_slash = s.rsplit("/", 1)[-1]
    last_colon = last_slash.rsplit(":", 1)[-1]
    return int(last_colon)


# --------------------------- S1 ~ S5 ---------------------------


def step_1_sql_only(g, conn):
    banner("S1. SQL 단독 --- 상품별 평균 평점 (집계 연습)")
    print("\n설명: SQL 의 GROUP BY + AVG + HAVING 으로 평균 평점 4점 이상 상품을 추립니다.")
    print("       리뷰는 DB 에 두는 것이 자연스러운 데이터 (집계가 빈번)입니다.\n")
    pretty_sql(SQL_S1_AVG_RATING)
    rows = run_sql(conn, SQL_S1_AVG_RATING)
    print_table(rows)
    print("\n  -> 인사이트: 집계는 SQL 의 본질적 장점 --- 인덱스만 있으면 밀리초 응답.")
    return rows


def step_2_sparql_only(g, conn):
    banner("S2. SPARQL 단독 --- 노트북 카테고리 상품 (그래프 패턴)")
    print("\n설명: belongsToCategory 관계를 따라가 카테고리 이름이 \"노트북\" 인 상품만.")
    print("       카테고리 분류는 그래프에 두는 것이 자연스러운 데이터 (의미 관계).\n")
    pretty_sparql(SPARQL_S2_LAPTOP)
    rows = run_sparql(g, SPARQL_S2_LAPTOP)
    print_table(rows)
    print("\n  -> 인사이트: ObjectProperty 한두 단계로 \"의미 기반 필터\" 가 됩니다.")
    return rows


def step_3_sql_to_sparql(g, conn):
    banner("S3. SQL --> SPARQL VALUES --- 고평점 상품의 카테고리·가격 결합")
    print("\n설명: 흐름 1 --- DB 집계로 좁힌 product_id 리스트를 SPARQL VALUES 절에 주입.")
    print("       \"평점 좋은 상품들의 카테고리와 가격을 알고 싶다\" 가 한 줄로 표현됩니다.\n")

    print("\n[1단계] SQL: 평균 평점 4 이상 product_id 추출")
    pretty_sql(SQL_S3_HIGH_RATED_IDS)
    sql_rows = run_sql(conn, SQL_S3_HIGH_RATED_IDS)
    ids = [int(r["product_id"]) for r in sql_rows]
    print(f"\n  - 추출된 product_id 개수 : {len(ids)}")
    print(f"  - 샘플 (앞 10개)         : {ids[:10]}")

    print("\n[2단계] SPARQL: VALUES 절로 그 ID 들의 이름·가격·카테고리 조회")
    pretty_sparql(SPARQL_S3_VALUES_TEMPLATE)
    rows = sparql_with_values(g, SPARQL_S3_VALUES_TEMPLATE, ids)
    print_table(rows)
    print("\n  -> 인사이트: SQL 결과를 SPARQL VALUES 로 주입하면 두 결과가 자연스럽게 결합됩니다.")
    return rows


def step_4_sparql_to_sql(g, conn):
    banner("S4. SPARQL --> SQL IN --- 노트북 카테고리의 평점 집계")
    print("\n설명: 흐름 2 --- 그래프로 좁힌 product IRI 리스트를 SQL IN 절 placeholder 로 주입.")
    print("       \"노트북 카테고리 상품들의 평균 평점이 어떨까\" 가 한 흐름으로 표현됩니다.\n")

    print("\n[1단계] SPARQL: 노트북 카테고리 product IRI 추출")
    pretty_sparql(SPARQL_S4_LAPTOP_IRIS)
    sparql_rows = run_sparql(g, SPARQL_S4_LAPTOP_IRIS)
    ids = [_iri_to_int(r["p"]) for r in sparql_rows]
    print(f"\n  - 추출된 product_id 개수 : {len(ids)}")
    print(f"  - 샘플 (앞 10개)         : {ids[:10]}")

    print("\n[2단계] SQL: IN 절로 그 ID 들의 평점 집계")
    pretty_sql(SQL_S4_IN_TEMPLATE)
    rows = sql_with_in(conn, SQL_S4_IN_TEMPLATE, ids)
    print_table(rows)
    print("\n  -> 인사이트: 그래프 분류 결과를 SQL IN 절로 주입하면 RDB 가 잘하는 집계로 이어집니다.")
    return rows


def step_5_persona(g, conn):
    banner("S5. 페르소나 통합 --- \"100만원 미만 + 평점 4↑ + 노트북\"")
    print("\n자연어 의도: \"100만원 안 넘고 평점 좋은 노트북 추천해 줘\"")
    print("\n조건 분해:")
    print("  - 가격 < 1,000,000   --> 온톨로지 (mall:hasPrice)")
    print("  - 카테고리 \"노트북\"  --> 온톨로지 (belongsToCategory)")
    print("  - 평균 평점 >= 4    --> DB 집계 (reviews.rating)\n")

    print("\n[1단계] SPARQL: 노트북 + 100만원 미만 product_id 도출")
    pretty_sparql(SPARQL_S5_LAPTOP_BUDGET)
    sparql_rows = run_sparql(g, SPARQL_S5_LAPTOP_BUDGET)
    graph_ids = [_iri_to_int(r["p"]) for r in sparql_rows]
    graph_meta = {_iri_to_int(r["p"]): (r["name"], r["price"]) for r in sparql_rows}
    print(f"\n  - 그래프 후보 ID 개수 : {len(graph_ids)}")
    print(f"  - 샘플 (앞 10개)      : {graph_ids[:10]}")

    print("\n[2단계] SQL: 그 ID 들 중 평균 평점 >= 4 인 product_id 만")
    pretty_sql(SQL_S5_GOOD_RATED_TEMPLATE)
    sql_rows = sql_with_in(conn, SQL_S5_GOOD_RATED_TEMPLATE, graph_ids)
    db_ids = {int(r["product_id"]) for r in sql_rows}
    print_table(sql_rows)

    print("\n[3단계] 교집합 --- 그래프 후보 ∩ DB 고평점")
    final_ids = sorted(set(graph_ids) & db_ids)
    final_rows = []
    db_score = {int(r["product_id"]): r for r in sql_rows}
    for pid in final_ids:
        name, price = graph_meta.get(pid, ("?", "?"))
        score = db_score.get(pid, {})
        final_rows.append({
            "product_id": pid,
            "name": name,
            "price": price,
            "avg_rating": score.get("avg_rating"),
            "n_reviews": score.get("n_reviews"),
        })
    print_table(final_rows)
    print(f"\n  - 최종 추천 상품 수 : {len(final_rows)}")
    print("\n  -> 인사이트: 한 자연어 요구가 두 도구의 협동(교집합)으로 답해집니다.")
    return final_rows


def step_6_r2rml_materialize(g, conn):
    banner("Step 6. R2RML 매핑 재현 --- rdflib 으로 reviews 머터리얼라이즈")
    print("\n설명: 외부 R2RML 엔진 없이 helpers.materialize_reviews() 로")
    print("      reviews 테이블을 가상 그래프에 직접 트리플로 추가합니다.")
    print("      추가 후엔 abox + 가상 reviews 가 한 그래프 안에 있어")
    print("      SPARQL 한 쿼리로 통합 검색이 가능합니다.\n")

    n = materialize_reviews(conn, g)
    print(f"  ✓ {n} 트리플 추가 (reviews → RDF)")

    # 통합 SPARQL: 가격 + 평점을 한 쿼리에 결합 (이전엔 두 단계 필요)
    sparql = """
    PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>
    SELECT ?name ?price ?rating WHERE {
      ?p a mall:Electronics ;
         mall:hasName ?name ;
         mall:hasPrice ?price .
      ?r mall:reviewOf ?p ;
         mall:hasRating ?rating .
      FILTER(?price < 1000000 && ?rating >= 4)
    }
    ORDER BY DESC(?rating) LIMIT 15
    """
    pretty_sparql(sparql)
    rows = run_sparql(g, sparql)
    print_table(rows)
    print("\n  → 인사이트: R2RML 매핑이 머터리얼라이즈된 후엔 RDB 결합이 SPARQL 단일 쿼리로 가능합니다.")
    return rows


# --------------------------- 실행기 ---------------------------


STEPS = [
    ("S1. SQL 단독 (상품별 평균 평점)", step_1_sql_only),
    ("S2. SPARQL 단독 (노트북 카테고리)", step_2_sparql_only),
    ("S3. SQL --> SPARQL VALUES (고평점 상품 풍부화)", step_3_sql_to_sparql),
    ("S4. SPARQL --> SQL IN (노트북 평점 집계)", step_4_sparql_to_sql),
    ("S5. 페르소나 통합 (100만원 미만 + 평점 4↑ + 노트북)", step_5_persona),
    ("S6. R2RML 매핑 재현 (rdflib 으로 reviews 머터리얼라이즈)", step_6_r2rml_materialize),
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
        description="SQL × SPARQL 시너지 실습 데모 (쉘 실행용)",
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

    banner("환경 설정 + ABox + DB 로드")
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
        print("\n  ⚠️  reviews 테이블이 비어 있습니다. 먼저 시드를 실행하세요:")
        print("      .venv/bin/python seed_reviews.py")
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
