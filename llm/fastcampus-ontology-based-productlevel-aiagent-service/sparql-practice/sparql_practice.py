#!/usr/bin/env python3
"""SPARQL 실습 데모 --- 쉘에서 직접 실행.

rdflib 는 pure-python 으로 SPARQL 1.1 을 실행하므로 Java 가 필요하지
않습니다. 설치 직후 바로 6 개 문제를 한꺼번에, 또는 한 단계씩 끊어서
살펴볼 수 있도록 설계되어 있습니다.

사용법:
    python sparql_practice.py              # Q1~Q6 전체 실행
    python sparql_practice.py --pause      # 단계마다 ENTER 대기 (강의용)
    python sparql_practice.py --steps 1,3  # 특정 문제만
    python sparql_practice.py --list       # 문제 목록만 보기

사전 요구사항:
    pip install -r requirements.txt
"""

from __future__ import annotations

import argparse
import sys

from helpers import load_graph, pretty_sparql, print_table, run_query


# --------------------------- Q1 ~ Q6 SPARQL 문자열 ---------------------------
# 학습자가 코드보다 SPARQL 문자열 자체에 집중할 수 있도록 모듈 상단에 모아둡니다.

SPARQL_Q1_BASIC = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?name WHERE {
  ?p a mall:Product ;
     mall:hasName ?name .
}
LIMIT 10
"""

# Q1 대안: rdflib 는 RDFS 서브클래스 추론을 자동으로 하지 않으므로
# `a mall:Product` 가 0건일 수 있습니다. 그 경우 단순 패턴으로 fallback.
SPARQL_Q1_BASIC_FALLBACK = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?name WHERE {
  ?p mall:hasName ?name ;
     mall:hasPrice ?price .
}
LIMIT 10
"""

SPARQL_Q2_FILTER = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?name ?price WHERE {
  ?p mall:hasName ?name ;
     mall:hasPrice ?price .
  FILTER(?price < 1000000)
}
ORDER BY ?price
LIMIT 10
"""

SPARQL_Q3_RELATION = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?name WHERE {
  ?p mall:hasName ?name ;
     mall:belongsToCategory ?cat .
  ?cat mall:hasCategoryName "노트북" .
}
LIMIT 10
"""

SPARQL_Q4_MULTI = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT DISTINCT ?name ?rating WHERE {
  ?p mall:hasName ?name ;
     mall:hasReview ?r .
  ?r mall:hasRating ?rating .
  FILTER(?rating >= 4)
}
ORDER BY DESC(?rating)
"""

SPARQL_Q5_ORDER_LIMIT = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?name ?price WHERE {
  ?p mall:hasName ?name ;
     mall:hasPrice ?price .
}
ORDER BY DESC(?price)
LIMIT 5
"""

SPARQL_Q6_AGGREGATE = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?cat_name (AVG(?rating) AS ?avg_rating) (COUNT(?r) AS ?n_reviews)
WHERE {
  ?p mall:belongsToCategory ?cat ;
     mall:hasReview ?r .
  ?r mall:hasRating ?rating .
  ?cat mall:hasCategoryName ?cat_name .
}
GROUP BY ?cat_name
ORDER BY DESC(?avg_rating)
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


# --------------------------- Q1 ~ Q6 ---------------------------


def step_1_basic(g):
    banner("Q1. 모든 상품 이름 (기본 패턴)")
    print("\n설명: ?p 라는 변수로 상품 노드를 잡고 mall:hasName 으로 이름을 받습니다.")
    print("       타입까지 명시적으로 거르려면 `a mall:Product` 를 추가합니다.\n")
    print("  📝 첫 쿼리 0건은 의도된 결과입니다. rdflib 는 RDFS subClassOf 추론을 자동 수행하지 않아")
    print("     `?p a mall:Product` 가 0건이며, 동일 의미를 표현하는 더 단순한 패턴으로 fallback 합니다.\n")
    pretty_sparql(SPARQL_Q1_BASIC)
    rows = run_query(g, SPARQL_Q1_BASIC)
    if not rows:
        # rdflib 는 RDFS 서브클래스 추론을 자동으로 하지 않습니다.
        # ABox 의 모든 상품이 mall:Electronics 타입이므로 `a mall:Product` 는
        # 0건이 됩니다. 단순 패턴으로 fallback 하여 동일 효과를 보입니다.
        print("\n  (참고: `a mall:Product` 매칭 0건 --- rdflib 는 RDFS 서브클래스")
        print("   추론을 자동으로 하지 않으므로, 단순 패턴으로 다시 시도합니다)\n")
        pretty_sparql(SPARQL_Q1_BASIC_FALLBACK)
        rows = run_query(g, SPARQL_Q1_BASIC_FALLBACK)
    print_table(rows)
    print("\n  → 인사이트: 트리플 패턴 한두 개로 \"전체 목록\" 이 곧바로 나옵니다.")
    return rows


def step_2_filter(g):
    banner("Q2. 100만원 미만 상품 (FILTER)")
    print("\n설명: 트리플 패턴은 `매칭`, FILTER 는 `사후 조건 검사`.")
    print("       FILTER 는 SQL WHERE 와 닮은 문법으로 수치 비교를 표현합니다.\n")
    pretty_sparql(SPARQL_Q2_FILTER)
    rows = run_query(g, SPARQL_Q2_FILTER)
    print_table(rows)
    print("\n  → 인사이트: ORDER BY 까지 함께 쓰면 곧바로 \"가성비 후보 리스트\" 가 됩니다.")
    return rows


def step_3_relation(g):
    banner("Q3. 노트북 카테고리만 (관계 따라가기)")
    print("\n설명: 상품 → belongsToCategory → 카테고리 → hasCategoryName \"노트북\".")
    print("       두 트리플 패턴을 ?cat 으로 묶어 그래프를 따라갑니다.\n")
    pretty_sparql(SPARQL_Q3_RELATION)
    rows = run_query(g, SPARQL_Q3_RELATION)
    print_table(rows)
    print("\n  → 인사이트: ObjectProperty 한두 단계만 따라가도 \"의미 기반 필터\" 가 됩니다.")
    return rows


def step_4_multi(g):
    banner("Q4. 평점 4점 이상 리뷰 있는 상품 (다중 패턴 + FILTER)")
    print("\n설명: 상품 → 리뷰 → 평점, 그리고 FILTER 로 4점 이상만.")
    print("       DISTINCT 로 같은 상품이 여러 번 나오는 것을 방지합니다.\n")
    pretty_sparql(SPARQL_Q4_MULTI)
    rows = run_query(g, SPARQL_Q4_MULTI)
    print_table(rows)
    print("\n  → 인사이트: 다중 트리플 패턴 + FILTER 로 \"품질 + 평점\" 조건을 결합합니다.")
    return rows


def step_5_order_limit(g):
    banner("Q5. 가격순 상위 5개 (ORDER BY + LIMIT)")
    print("\n설명: ORDER BY DESC(?price) + LIMIT 5 로 상위 5개만 추립니다.")
    print("       OFFSET 까지 추가하면 곧바로 페이지네이션이 됩니다.\n")
    pretty_sparql(SPARQL_Q5_ORDER_LIMIT)
    rows = run_query(g, SPARQL_Q5_ORDER_LIMIT)
    print_table(rows)
    print("\n  → 인사이트: 결과 가공 절은 \"질의 결과의 사용성\" 을 결정합니다.")
    print("  💡 첫 행의 20,241,104원은 abox.ttl 의 데이터 오류 사례입니다 (날짜 → 가격 오기입).")
    return rows


def step_6_aggregate(g):
    banner("Q6. 카테고리별 평균 평점 (GROUP BY + AVG, 보너스)")
    print("\n설명: GROUP BY 로 카테고리 이름별로 묶고, AVG/COUNT 로 집계합니다.")
    print("       SQL 의 GROUP BY 와 의미가 거의 같습니다.\n")
    pretty_sparql(SPARQL_Q6_AGGREGATE)
    rows = run_query(g, SPARQL_Q6_AGGREGATE)
    print_table(rows)
    print("\n  → 인사이트: 집계 함수까지 결합하면 SPARQL 만으로 BI 수준 질의가 가능합니다.")
    return rows


# --------------------------- 실행기 ---------------------------


STEPS = [
    ("Q1. 모든 상품 이름 (기본 패턴)", step_1_basic),
    ("Q2. 100만원 미만 상품 (FILTER)", step_2_filter),
    ("Q3. 노트북 카테고리만 (관계 따라가기)", step_3_relation),
    ("Q4. 평점 4점 이상 리뷰 (다중 + FILTER)", step_4_multi),
    ("Q5. 가격순 상위 5개 (ORDER BY + LIMIT)", step_5_order_limit),
    ("Q6. 카테고리별 평균 평점 (집계 보너스)", step_6_aggregate),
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
        description="SPARQL 쇼핑 에이전트 실습 데모 (쉘 실행용)",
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

    banner("환경 설정 + ABox/Review 로드")
    g = load_graph()
    n_triples = len(g)
    print(f"📁 데이터 로드 완료")
    print(f"  • 트리플 수    : {n_triples:,}")
    print(f"  • Java         : 불필요 (rdflib pure-python)")
    wait_user(args.pause)

    for n in selected:
        if 1 <= n <= len(STEPS):
            _, fn = STEPS[n - 1]
            fn(g)
            wait_user(args.pause)
        else:
            print(f"⚠️  알 수 없는 문제: {n}")

    print("\n✅ 실습 종료")


if __name__ == "__main__":
    main()
