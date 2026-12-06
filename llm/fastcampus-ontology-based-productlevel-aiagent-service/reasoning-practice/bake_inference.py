#!/usr/bin/env python3
"""한 번 추론, 여러 번 질의 --- SWRL 14 룰을 미리 실행하여 영속화합니다.

이 스크립트는 다음 작업을 합니다.

1. owlready2 World 를 만들고 ABox + Review TTL 을 한 그래프로 합쳐 로드
2. SWRL 14 룰을 등록 (분류 / 검증 / 필터링 / 추천 / 관계 도출)
3. Pellet 으로 한 번 추론 (swrlb builtin 지원)
4. 추론 결과(원본 + 도출 트리플)를 ``data/abox_inferred.ttl`` 로 저장

이후 실습(``reasoning_practice.py``)은 Java 가 필요 없습니다.
rdflib 가 pure-python 으로 inferred TTL 을 그대로 읽고 SPARQL 을 실행합니다.

사용법::

    .venv/bin/python bake_inference.py
"""

from __future__ import annotations

import io
import os
import sys
import time
import contextlib

import rdflib
from owlready2 import (
    Imp,
    ObjectProperty,
    Thing,
    World,
    sync_reasoner_pellet,
)


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2"
DATA_DIR = "data"
ABOX_PATH = os.path.join(DATA_DIR, "abox.ttl")
REVIEW_PATH = os.path.join(DATA_DIR, "review.ttl")
OUT_PATH = os.path.join(DATA_DIR, "abox_inferred.ttl")


# ------------------------------------------------------------------
# SWRL 14 룰 (swrl-practice/swrl_rules.py 와 동일 의미)
# ------------------------------------------------------------------

USER_INDIVIDUALS = [
    "GeneralUser",
    "StudentUser",
    "ProfessionalUser",
    "ValueShopper",
    "CasualUser",
]

RULES: list[tuple[str, str]] = [
    # 분류
    ("HighRated",
     "Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s) "
     "^ greaterThanOrEqual(?s, 4) -> HighRated(?p)"),
    ("LowRated",
     "Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s) "
     "^ lessThanOrEqual(?s, 2) -> LowRated(?p)"),
    ("BudgetFriendly",
     "Product(?p) ^ hasPrice(?p, ?price) "
     "^ lessThanOrEqual(?price, 1000000) -> BudgetFriendly(?p)"),
    ("PremiumProduct",
     "Product(?p) ^ hasPrice(?p, ?price) "
     "^ greaterThanOrEqual(?price, 2000000) -> PremiumProduct(?p)"),
    ("MidRange",
     "Product(?p) ^ hasPrice(?p, ?price) "
     "^ greaterThan(?price, 1000000) ^ lessThan(?price, 2000000) "
     "-> MidRange(?p)"),
    # 검증
    ("PriceAnomaly",
     "Product(?p) ^ hasPrice(?p, ?price) "
     "^ lessThanOrEqual(?price, 1000) -> PriceAnomaly(?p)"),
    ("SuspiciousReviewProduct",
     "Product(?p) "
     "^ hasReview(?p, ?r1) ^ hasRating(?r1, ?s1) ^ greaterThanOrEqual(?s1, 5) "
     "^ hasReview(?p, ?r2) ^ hasRating(?r2, ?s2) ^ lessThanOrEqual(?s2, 1) "
     "-> SuspiciousReviewProduct(?p)"),
    # 필터링
    ("StudentFriendly",
     "BudgetFriendly(?p) ^ HighRated(?p) -> StudentFriendly(?p)"),
    ("Professional",
     "PremiumProduct(?p) ^ HighRated(?p) -> Professional(?p)"),
    ("WorthChecking",
     "MidRange(?p) ^ HighRated(?p) -> WorthChecking(?p)"),
    # 추천
    ("RecommendToAll",
     "HighRated(?p) -> recommendedFor(?p, GeneralUser)"),
    ("RecommendForStudent",
     "StudentFriendly(?p) -> recommendedFor(?p, StudentUser)"),
    ("RecommendForProfessional",
     "Professional(?p) -> recommendedFor(?p, ProfessionalUser)"),
    # 관계 도출
    ("SameCategoryAsHighRated",
     "HighRated(?p1) ^ belongsToCategory(?p1, ?c) "
     "^ Product(?p2) ^ belongsToCategory(?p2, ?c) "
     "-> relatedTo(?p2, ?p1)"),
]


# ------------------------------------------------------------------
# 보조 유틸
# ------------------------------------------------------------------


def banner(title: str) -> None:
    bar = "=" * 72
    print(f"\n{bar}\n  {title}\n{bar}")


def _strip_buggy_disjoint_axiom(g: rdflib.Graph) -> None:
    """abox.ttl 의 AllDisjointClasses 축약을 제거합니다.

    Electronics/Fashion/Food/Product 가 같은 disjoint 그룹에 들어 있어
    Pellet 이 일관성 검사에서 거부합니다. 실습 흐름에 무해하게 제거합니다.
    """
    OWL = rdflib.namespace.OWL
    RDF = rdflib.namespace.RDF
    bad_nodes = list(g.subjects(RDF.type, OWL.AllDisjointClasses))
    for n in bad_nodes:
        for _, _, lst_head in g.triples((n, OWL.members, None)):
            cur = lst_head
            while cur and cur != RDF.nil:
                nxt = next(g.objects(cur, RDF.rest), None)
                g.remove((cur, None, None))
                cur = nxt
        g.remove((n, None, None))
        g.remove((None, None, n))


# ------------------------------------------------------------------
# 단계별 함수
# ------------------------------------------------------------------


def step_load_world():
    banner("Step 1. ABox + Review 로드")
    if not os.path.exists(ABOX_PATH):
        raise FileNotFoundError(f"ABox 파일을 찾을 수 없습니다: {ABOX_PATH}")

    g = rdflib.Graph()
    g.parse(ABOX_PATH, format="turtle")
    if os.path.exists(REVIEW_PATH):
        g.parse(REVIEW_PATH, format="turtle")
    n_input = len(g)
    print(f"  - 입력 트리플 수 : {n_input:,}")

    _strip_buggy_disjoint_axiom(g)
    rdfxml = g.serialize(format="xml")
    if isinstance(rdfxml, str):
        rdfxml = rdfxml.encode("utf-8")

    world = World()
    onto = world.get_ontology(MALL_IRI).load(fileobj=io.BytesIO(rdfxml))
    print(f"  - 온톨로지 IRI  : {onto.base_iri}")
    print("  ✓ Step 1 완료 --- World 로드")
    return world, onto, n_input


def step_declare_classes(onto):
    banner("Step 2. 도출 클래스 / 사용자 / recommendedFor 선언")
    with onto:

        class User(Thing):
            pass

        # 도출 클래스 (Product 의 하위 클래스로 선언)
        class HighRated(onto.Product): pass
        class LowRated(onto.Product): pass
        class BudgetFriendly(onto.Product): pass
        class PremiumProduct(onto.Product): pass
        class MidRange(onto.Product): pass
        class PriceAnomaly(onto.Product): pass
        class SuspiciousReviewProduct(onto.Product): pass
        class StudentFriendly(onto.Product): pass
        class Professional(onto.Product): pass
        class WorthChecking(onto.Product): pass

        class recommendedFor(ObjectProperty):
            domain = [onto.Product]
            range = [onto.User]

        for name in USER_INDIVIDUALS:
            onto.User(name)

    print(f"  - User 개체     : {len(USER_INDIVIDUALS)}")
    print("  ✓ Step 2 완료 --- 클래스 선언")


def step_register_rules(onto):
    banner("Step 3. SWRL 14 룰 등록")
    ok = 0
    for name, swrl in RULES:
        try:
            with onto:
                rule = Imp()
                rule.set_as_rule(swrl)
            ok += 1
        except Exception as e:  # pragma: no cover
            print(f"  ✗ Rule failed: {name} ({type(e).__name__})")
    print(f"  - 등록된 룰      : {ok} / {len(RULES)}")
    print("  ✓ Step 3 완료 --- 룰 등록")


def step_run_reasoner(world):
    banner("Step 4. Pellet 추론 실행 (SWRL builtin 지원)")
    if not os.environ.get("JAVA_HOME"):
        print("  ⚠️  JAVA_HOME 미설정 --- Pellet 호출이 실패할 수 있습니다.")
    t0 = time.time()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sync_reasoner_pellet(
            world,
            infer_property_values=True,
            debug=0,
        )
    elapsed = time.time() - t0
    print(f"  - 추론 소요      : {elapsed:.2f}s")
    print("  ✓ Step 4 완료 --- 추론 종료")


def step_export(world, n_input: int):
    banner("Step 5. owlready2 -> rdflib -> Turtle 영속화")
    rdf_graph = world.as_rdflib_graph()
    n_output = len(rdf_graph)

    out_g = rdflib.Graph()
    out_g.bind("mall", rdflib.Namespace("https://fastcampus.co.kr/data_online_ontology2/"))
    out_g.bind("cat", rdflib.Namespace("https://fastcampus.co.kr/data_online_ontology2/category/"))
    for t in rdf_graph:
        out_g.add(t)

    # rdflib 는 RDFS subClassOf 추론을 자동 수행하지 않으므로, 도출 클래스
    # (HighRated, BudgetFriendly 등)로만 typing 된 Product 들에게 부모 타입
    # `mall:Product` 를 명시적으로 부여한다. 이로써 질의 시 `?p a mall:Product`
    # 패턴이 그대로 동작한다.
    RDF_TYPE = rdflib.RDF.type
    MALL = rdflib.Namespace("https://fastcampus.co.kr/data_online_ontology2/")
    PRODUCT_SUBCLASSES = {
        MALL.Product,
        MALL.HighRated, MALL.LowRated,
        MALL.BudgetFriendly, MALL.PremiumProduct, MALL.MidRange,
        MALL.PriceAnomaly, MALL.SuspiciousReviewProduct,
        MALL.StudentFriendly, MALL.Professional, MALL.WorthChecking,
    }
    product_subjects = {
        s for s, _, o in out_g.triples((None, RDF_TYPE, None))
        if o in PRODUCT_SUBCLASSES
    }
    n_added = 0
    for s in product_subjects:
        if (s, RDF_TYPE, MALL.Product) not in out_g:
            out_g.add((s, RDF_TYPE, MALL.Product))
            n_added += 1

    out_g.serialize(destination=OUT_PATH, format="turtle")
    size_kb = os.path.getsize(OUT_PATH) / 1024.0
    n_final = len(out_g)

    print(f"  - 입력 트리플       : {n_input:,}")
    print(f"  - 추론 후 트리플    : {n_output:,}  (Δ {n_output - n_input:+,})")
    print(f"  - Product 타입 보강 : +{n_added:,}")
    print(f"  - 최종 트리플       : {n_final:,}")
    print(f"  - 저장 경로         : {OUT_PATH}")
    print(f"  - 파일 크기         : {size_kb:.1f} KB")
    print("  ✓ Step 5 완료 --- 영속화 완료")


# ------------------------------------------------------------------
# main
# ------------------------------------------------------------------


def main() -> None:
    banner("\U0001F9E0 복합 추론 영속화 (bake_inference.py)")
    print("  목표: SWRL 14 룰을 한 번 추론하고 결과를 abox_inferred.ttl 로 저장합니다.")

    world, onto, n_input = step_load_world()
    step_declare_classes(onto)
    step_register_rules(onto)
    step_run_reasoner(world)
    step_export(world, n_input)

    banner("✅ 완료 --- 다음 단계: reasoning_practice.py 실행")
    print("  .venv/bin/python reasoning_practice.py")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        print(f"✗ 파일 누락: {e}", file=sys.stderr)
        sys.exit(1)
