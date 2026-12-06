#!/usr/bin/env python3
"""복합 추론 실습 데모 --- 쉘에서 직접 실행.

bake_inference.py 가 만든 ``data/abox_inferred.ttl`` 을 rdflib 로 로드하여
SWRL 룰을 SPARQL 로 변환한 5 문제를 한꺼번에 또는 한 단계씩 살펴봅니다.

사용법::

    python reasoning_practice.py              # R1~R5 전체 실행
    python reasoning_practice.py --pause      # 단계마다 ENTER 대기 (강의용)
    python reasoning_practice.py --steps 1,3  # 특정 문제만
    python reasoning_practice.py --list       # 문제 목록만 보기

사전 요구사항::

    .venv/bin/pip install -r requirements.txt
    .venv/bin/python bake_inference.py    # data/abox_inferred.ttl 생성
"""

from __future__ import annotations

import argparse
import sys

from helpers import load_inferred_graph, pretty_sparql, print_table, run_query


# --------------------------- R1 ~ R5 SPARQL 문자열 ---------------------------
# 학습자가 코드보다 SPARQL 문자열에 집중할 수 있도록 모듈 상단에 모아둡니다.

SPARQL_R1_HIGH_RATED = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT DISTINCT ?name WHERE {
  ?p a mall:Product ;
     mall:hasName ?name ;
     mall:hasReview ?r .
  ?r mall:hasRating ?s .
  FILTER(?s >= 4)
}
LIMIT 15
"""

SPARQL_R1_FALLBACK = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT DISTINCT ?name WHERE {
  ?p mall:hasName ?name ;
     mall:hasReview ?r .
  ?r mall:hasRating ?s .
  FILTER(?s >= 4)
}
LIMIT 15
"""

SPARQL_R2_BEST_DEAL = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?name ?price WHERE {
  ?p mall:hasName ?name ;
     mall:hasPrice ?price ;
     mall:hasReview ?r .
  ?r mall:hasRating ?s .
  FILTER(?price <= 1000000 && ?s >= 4)
}
ORDER BY ?price
LIMIT 15
"""

SPARQL_R3_PERSONA1 = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT DISTINCT ?name ?price WHERE {
  ?p a mall:Product ;
     mall:hasName ?name ;
     mall:hasPrice ?price ;
     mall:hasReview ?r ;
     mall:belongsToCategory ?cat .
  ?r mall:hasRating ?s .
  ?cat mall:hasCategoryName ?cname .
  FILTER(STR(?cname) = "노트북")
  FILTER(?price <= 1000000 && ?s >= 4)
}
ORDER BY ?price
LIMIT 15
"""

SPARQL_R4_PERSONA2 = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT DISTINCT ?name ?price WHERE {
  ?p a mall:Product ;
     mall:hasName ?name ;
     mall:hasPrice ?price ;
     mall:hasReview ?r ;
     mall:belongsToCategory ?cat .
  ?r mall:hasRating ?s .
  ?cat mall:hasCategoryName ?cname .
  FILTER(STR(?cname) = "태블릿")
  FILTER(?price <= 500000 && ?s >= 4)
}
ORDER BY ?price
LIMIT 15
"""

SPARQL_R5_CONSTRUCT = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>
PREFIX user: <https://fastcampus.co.kr/data_online_ontology2/user/>

CONSTRUCT {
  ?p mall:recommendedFor user:GeneralUser .
}
WHERE {
  ?p a mall:Product ;
     mall:hasReview ?r .
  ?r mall:hasRating ?s .
  FILTER(?s >= 4)
}
LIMIT 30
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


# --------------------------- R1 ~ R5 ---------------------------


def step_1_high_rated(g):
    banner("R1. SWRL HighRated --> SPARQL 변환")
    print("\nSWRL: Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s)")
    print("        ^ swrlb:greaterThanOrEqual(?s, 4) -> HighRated(?p)")
    print("\n의도 분해:")
    print("  - 평점 4점 이상 리뷰를 가진 상품")
    print("  - swrlb:greaterThanOrEqual --> SPARQL FILTER(?s >= 4)\n")
    pretty_sparql(SPARQL_R1_HIGH_RATED)
    rows = run_query(g, SPARQL_R1_HIGH_RATED)
    if not rows:
        print("\n  (참고: `?p a mall:Product` 매칭 0건 --- rdflib 는 RDFS 서브클래스")
        print("   추론을 자동 수행하지 않습니다. 단순 패턴으로 fallback 합니다.)\n")
        pretty_sparql(SPARQL_R1_FALLBACK)
        rows = run_query(g, SPARQL_R1_FALLBACK)
    print_table(rows)
    print("\n  -> 인사이트: SWRL 룰 한 줄이 SPARQL FILTER 한 줄로 옮겨집니다.")
    return rows


def step_2_best_deal(g):
    banner("R2. BestDeal = HighRated ∩ BudgetFriendly (다중 조건 결합)")
    print("\nSWRL: 2 룰 + 1 체이닝 (Product->Budget, Product->HighRated, ->BestDeal)")
    print("\n의도 분해:")
    print("  - 100만원 이하 + 평점 4점 이상")
    print("  - 다중 SWRL 체이닝이 단일 SPARQL 패턴 + FILTER 결합으로 평면화\n")
    pretty_sparql(SPARQL_R2_BEST_DEAL)
    rows = run_query(g, SPARQL_R2_BEST_DEAL)
    print_table(rows)
    print("\n  -> 인사이트: SWRL 의 룰 체이닝은 SPARQL 의 다중 트리플 + 다중 FILTER 와 동치입니다.")
    return rows


def step_3_persona1(g):
    banner("R3. 페르소나 1 --- \"가성비 게이밍 노트북\" (학생용)")
    print("\n자연어 의도: \"게임도 하고 과제도 하는 대학생용\" 노트북")
    print("\n의도 분해:")
    print("  - 100만원 이하 (BudgetFriendly)")
    print("  - 평점 4점 이상 (HighRated)")
    print("  - 카테고리 \"노트북\"\n")
    pretty_sparql(SPARQL_R3_PERSONA1)
    rows = run_query(g, SPARQL_R3_PERSONA1)
    print_table(rows)
    print("\n  -> 인사이트: 자연어 한 문장이 한 SPARQL 쿼리로 매핑됩니다.")
    return rows


def step_4_persona2(g):
    banner("R4. 페르소나 2 --- \"선물용 가성비 태블릿\"")
    print("\n자연어 의도: 50만원 이하 + 평점 좋은 태블릿 선물")
    print("\n의도 분해:")
    print("  - 50만원 이하 (선물 예산)")
    print("  - 평점 4점 이상 (선물 신뢰)")
    print("  - 카테고리 \"태블릿\"\n")
    pretty_sparql(SPARQL_R4_PERSONA2)
    rows = run_query(g, SPARQL_R4_PERSONA2)
    print_table(rows)
    print("\n  -> 인사이트: 다른 페르소나 = 다른 FILTER + 다른 카테고리만 바꿉니다.")
    return rows


def step_5_construct(g):
    banner("R5. CONSTRUCT 로 추천 트리플 생성")
    print("\nSWRL: HighRated(?p) -> recommendedFor(?p, GeneralUser)")
    print("\n의도 분해:")
    print("  - SWRL Head 의 ObjectProperty 도출 = SPARQL CONSTRUCT")
    print("  - 결과 그래프를 ABox 에 합치면 영속화 가능합니다\n")
    pretty_sparql(SPARQL_R5_CONSTRUCT)
    rows = run_query(g, SPARQL_R5_CONSTRUCT)
    print(f"\n  생성된 트리플 수: {len(rows)} 건")
    if rows:
        print("\n  생성된 트리플 샘플 (상위 10):")
        print_table(rows[:10], headers=["subject", "predicate", "object"], max_rows=10)
    print("\n  -> 인사이트: CONSTRUCT 는 SWRL Head 의 ObjectProperty 도출과 같은 효과입니다.")
    return rows


# --------------------------- 실행기 ---------------------------


STEPS = [
    ("R1. SWRL HighRated --> SPARQL 변환", step_1_high_rated),
    ("R2. BestDeal 다중 조건 결합", step_2_best_deal),
    ("R3. 페르소나 1 (가성비 게이밍 학생)", step_3_persona1),
    ("R4. 페르소나 2 (선물용 태블릿)", step_4_persona2),
    ("R5. CONSTRUCT 추천 트리플 생성", step_5_construct),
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
        description="복합 추론 실습 데모 (SWRL --> SPARQL, 쉘 실행용)",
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

    banner("환경 설정 + 추론 그래프 로드 (abox_inferred.ttl)")
    try:
        g = load_inferred_graph()
    except FileNotFoundError as e:
        print(f"✗ {e}", file=sys.stderr)
        sys.exit(1)

    n_triples = len(g)
    print(f"\U0001F4C1 데이터 로드 완료")
    print(f"  - 추론 후 트리플 수 : {n_triples:,}")
    print(f"  - Java              : 불필요 (rdflib pure-python)")
    print(f"  - 추론              : 사전 영속화 (bake_inference.py)")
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
