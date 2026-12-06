#!/usr/bin/env python3
"""SWRL 실습 데모 — 쉘에서 직접 실행.

owlready2 는 Java 위의 Pellet 을 subprocess 로 호출하기 때문에
브라우저-only 환경(JupyterLite/Pyodide)에서는 실행 불가.
이 스크립트는 터미널에서 한 번에 데모를 보여주거나
한 단계씩 끊어서 살펴볼 수 있도록 설계되어 있다.

사용법:
    python swrl_practice.py              # Step 1~9 전체 실행
    python swrl_practice.py --pause      # 단계마다 ENTER 대기 (강의용)
    python swrl_practice.py --steps 1,3  # 특정 단계만
    python swrl_practice.py --list       # 단계 목록만 보기

사전 요구사항:
    pip install owlready2 pandas rdflib
    export JAVA_HOME=$(brew --prefix openjdk)/libexec/openjdk.jdk/Contents/Home
"""

from __future__ import annotations

import argparse
import os
import sys

from owlready2 import Thing

from helpers import (
    add_rule,
    first,
    load_world,
    run_reasoner,
    show_class_members,
    show_recommendations,
    summarize_inferences,
)
from swrl_rules import RULES, RULES_BY_CATEGORY, USER_INDIVIDUALS, print_rule


# --------------------------- Step 별 SWRL 규칙 ---------------------------

SWRL_HIGH_RATED = (
    "Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s) "
    "^ greaterThanOrEqual(?s, 4) -> HighRated(?p)"
)

SWRL_BUDGET = (
    "Product(?p) ^ hasPrice(?p, ?price) "
    "^ lessThanOrEqual(?price, 1000000) -> BudgetFriendly(?p)"
)

SWRL_BEST_DEAL = "HighRated(?p) ^ BudgetFriendly(?p) -> BestDeal(?p)"

SWRL_RECOMMEND_TO_ALL = "HighRated(?p) -> recommendedFor(?p, GeneralUser)"


# --------------------------- 출력 유틸 ---------------------------

def banner(title: str) -> None:
    bar = "=" * 72
    print(f"\n{bar}\n  {title}\n{bar}")


def subsection(title: str) -> None:
    print(f"\n--- {title} ---")


def wait_user(enabled: bool) -> None:
    if not enabled:
        return
    try:
        input("\n  ⏎  ENTER to continue ...")
    except (EOFError, KeyboardInterrupt):
        sys.exit(0)


# --------------------------- Step 1 ~ 9 ---------------------------

def _declare_user_schema(onto):
    """사용자 도메인 (User 클래스 + 사용자 개체) 만 선언한다.

    파생 클래스(HighRated, BudgetFriendly, ...) 와 추천/관계 속성
    (recommendedFor, relatedTo) 은 helpers.add_rule() 안에서 룰 head 로부터
    자동 선언되므로, 여기서 미리 만들어 두지 않는다 — 즉, "룰을 추가하는 행위"
    가 곧 "파생 클래스를 온톨로지에 도입하는 행위" 가 되어, Step 1 시점의
    ABox 에는 derived class 가 존재하지 않는다.
    """
    with onto:
        class User(Thing): pass
        for user_name in USER_INDIVIDUALS:
            onto.User(user_name)


def step_1_setup_and_load():
    banner("Step 1. 환경 설정 + ABox/Review 로드 + 사용자 스키마 선언")
    if not os.environ.get("JAVA_HOME"):
        print("⚠️  JAVA_HOME 미설정 — Pellet 호출이 실패할 수 있습니다.")
        print("    export JAVA_HOME=$(brew --prefix openjdk)/libexec/openjdk.jdk/Contents/Home\n")
    world, onto = load_world()
    _declare_user_schema(onto)
    products = list(onto.Product.instances())
    reviews = list(onto.Review.instances())
    print("📁 데이터 로드 완료")
    print(f"  • 온톨로지 IRI : {onto.base_iri}")
    print(f"  • 상품 수      : {len(products)}")
    print(f"  • 리뷰 수      : {len(reviews)}")
    print(f"  • 사용자 스키마 선언 완료 (User + {len(USER_INDIVIDUALS)} 개체)")
    print(f"  • 파생 클래스(HighRated 등) 는 아직 없음 — add_rule 시점에 도입됨")
    return world, onto, products


def step_2_explore(onto, products):
    banner("Step 2. 데이터 탐색")
    subsection("카테고리")
    for c in onto.Category.instances():
        print(f"  - {c.name}: {first(c.hasCategoryName)}")
    subsection("상품 샘플 5개")
    for p in products[:5]:
        price = first(p.hasPrice)
        price_s = f"{price:,.0f}원" if price is not None else "-"
        print(f"  - id={p.name}  {first(p.hasName)}  ({price_s})")


def step_3_pattern1_classification(onto):
    banner("Step 3. 패턴 1 — 자동 분류 규칙 (HighRated)")
    print("\n설명: 평점 4점 이상의 리뷰를 하나라도 가진 상품은 HighRated 로 분류.")
    print(f"\nSWRL:\n  {SWRL_HIGH_RATED}\n")
    add_rule(onto, "HighRated", SWRL_HIGH_RATED)


def step_4_pattern2_filter(onto):
    banner("Step 4. 패턴 2 — 수치 필터링 규칙 (BudgetFriendly)")
    print("\n설명: 가격이 100만원 이하인 상품을 BudgetFriendly 로 분류.")
    print(f"\nSWRL:\n  {SWRL_BUDGET}\n")
    add_rule(onto, "BudgetFriendly", SWRL_BUDGET)


def step_5_pattern3_chain(onto):
    banner("Step 5. 패턴 3 — 다중 조건 규칙 (BestDeal = HighRated ∩ Budget)")
    print("\n설명: 두 규칙의 결과를 조건으로 사용하는 규칙 체이닝.")
    print(f"\nSWRL:\n  {SWRL_BEST_DEAL}\n")
    add_rule(onto, "BestDeal", SWRL_BEST_DEAL)


def step_6_declare_and_reason(onto, world):
    banner("Step 6. Pellet 추론 실행 + 결과 검증")
    print("\n파생 클래스(HighRated 등)는 Step 3~5 의 add_rule 호출 시 head 로부터")
    print("자동 도입되었고, 지금은 멤버가 비어 있는 상태다. Pellet 을 돌려")
    print("ABox + 룰로부터 멤버를 채워 넣은 결과를 확인한다.\n")
    run_reasoner(world)
    show_class_members(onto, "HighRated", limit=10)
    show_class_members(onto, "BudgetFriendly", limit=10)
    show_class_members(onto, "BestDeal", limit=10)


def step_7_pattern4_recommend(world, onto):
    banner("Step 7. 패턴 4 — 관계 도출 규칙 (recommendedFor)")
    print("\n설명: Head 가 ObjectProperty 인 규칙은 그래프에 새 엣지를 추가한다.")
    print(f"\nSWRL:\n  {SWRL_RECOMMEND_TO_ALL}\n")
    add_rule(onto, "RecommendToAll", SWRL_RECOMMEND_TO_ALL)
    run_reasoner(world)
    show_recommendations(onto, "GeneralUser")


def step_8_browse_14_rules():
    banner("Step 8. 14개 규칙 라이브러리 살펴보기")
    print(f"\n전체 {len(RULES)}개 규칙 — 카테고리별 분포")
    for cat, group in RULES_BY_CATEGORY.items():
        names = ", ".join(r["name"] for r in group)
        print(f"  [{cat:6s}] {len(group)}개 — {names}")
    subsection("예시 규칙 출력 (PremiumProduct)")
    print_rule("PremiumProduct")
    subsection("예시 규칙 출력 (SameCategoryAsHighRated)")
    print_rule("SameCategoryAsHighRated")


def step_9_run_all_14():
    banner("Step 9. 14개 규칙 일괄 실행 + 결과 검증")
    print("\n새 World 를 만들어 14개 규칙을 한꺼번에 등록하고 Pellet 으로 추론합니다.\n")

    world, onto = load_world()
    _declare_user_schema(onto)

    for r in RULES:
        add_rule(onto, r["name"], r["swrl"])

    run_reasoner(world)

    subsection("클래스별 인스턴스 카운트")
    for cls_name in [
        "HighRated", "LowRated",
        "BudgetFriendly", "PremiumProduct", "MidRange",
        "PriceAnomaly", "SuspiciousReviewProduct",
        "StudentFriendly", "Professional", "WorthChecking",
    ]:
        cls = onto[cls_name]
        n = len(list(cls.instances())) if cls else 0
        print(f"  {cls_name:25s} : {n:3d} 개")

    subsection("PriceAnomaly — 데이터 품질 검증 결과")
    show_class_members(onto, "PriceAnomaly", limit=8)

    subsection("SuspiciousReviewProduct — 5점/1점 리뷰 동시 보유")
    show_class_members(onto, "SuspiciousReviewProduct", limit=8)

    subsection("StudentFriendly — Budget ∩ HighRated")
    show_class_members(onto, "StudentFriendly", limit=8)

    subsection("Professional — Premium ∩ HighRated")
    show_class_members(onto, "Professional", limit=8)

    subsection("추천 결과")
    for user in ("GeneralUser", "StudentUser", "ProfessionalUser"):
        show_recommendations(onto, user)


# --------------------------- 실행기 ---------------------------

STEPS = [
    ("환경 설정 + 데이터 로드",            None),  # 항상 실행 (다른 step의 전제)
    ("데이터 탐색",                        None),
    ("패턴 1 — 자동 분류 (HighRated)",     None),
    ("패턴 2 — 수치 필터링 (Budget)",      None),
    ("패턴 3 — 다중 조건 (BestDeal)",      None),
    ("Pellet 추론 실행 + 결과 검증",       None),
    ("패턴 4 — 관계 도출 (recommendedFor)", None),
    ("14개 규칙 라이브러리 살펴보기",       None),
    ("14개 규칙 일괄 실행 + 결과 검증",     None),
]


def parse_steps(spec: str) -> list[int]:
    if spec == "all":
        return list(range(1, 10))
    out = []
    for token in spec.split(","):
        token = token.strip()
        if not token:
            continue
        out.append(int(token))
    return sorted(set(out))


def list_steps() -> None:
    print("사용 가능한 단계:")
    for i, (name, _) in enumerate(STEPS, start=1):
        print(f"  {i}. {name}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="SWRL 쇼핑 에이전트 실습 데모 (쉘 실행용)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("--steps", default="all",
                    help="실행 단계: 'all' 또는 콤마 구분 (예: 1,3,9)")
    ap.add_argument("--pause", action="store_true",
                    help="단계마다 ENTER 입력을 기다림 (강의 시연용)")
    ap.add_argument("--list", action="store_true",
                    help="단계 목록만 출력하고 종료")
    args = ap.parse_args()

    if args.list:
        list_steps()
        return

    selected = parse_steps(args.steps)

    # Step 1~7 은 같은 World/onto 를 공유한다. Step 9 만 새 World 를 사용.
    needs_shared_world = any(s in selected for s in (1, 2, 3, 4, 5, 6, 7))
    world = onto = products = None

    if needs_shared_world:
        # Step 1 은 항상 먼저 돌려서 world/onto/products 를 만든다.
        world, onto, products = step_1_setup_and_load()
        if 1 not in selected:
            print("\n(Step 1 은 다른 단계의 전제라 자동 실행됨)")
        wait_user(args.pause and 1 in selected)

    for n in selected:
        if n == 1:
            continue  # 이미 위에서 실행
        elif n == 2:
            step_2_explore(onto, products)
        elif n == 3:
            step_3_pattern1_classification(onto)
        elif n == 4:
            step_4_pattern2_filter(onto)
        elif n == 5:
            step_5_pattern3_chain(onto)
        elif n == 6:
            step_6_declare_and_reason(onto, world)
        elif n == 7:
            step_7_pattern4_recommend(world, onto)
        elif n == 8:
            step_8_browse_14_rules()
        elif n == 9:
            step_9_run_all_14()
        else:
            print(f"⚠️  알 수 없는 단계: {n}")
            continue
        wait_user(args.pause)

    print("\n✅ 데모 종료")


if __name__ == "__main__":
    main()
