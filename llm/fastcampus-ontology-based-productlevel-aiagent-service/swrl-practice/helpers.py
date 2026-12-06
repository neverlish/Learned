"""SWRL 실습용 owlready2 헬퍼 모듈.

이 모듈은 owlready2 보일러플레이트(World 생성, 온톨로지 로드, 룰 등록,
Pellet 추론기 실행, 결과 출력 등)를 한 곳에 모아두어 
SWRL 규칙 자체에만 집중할 수 있도록 도와줍니다.
"""

from __future__ import annotations

import io
import os
import re
import sys
import time
import types
import contextlib
from typing import Optional, Tuple, Iterable

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None  # 노트북에서 pandas 가 없을 경우의 안전장치

from owlready2 import World, Imp, ObjectProperty, sync_reasoner_pellet


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2"


def load_world(
    abox_path: str = "data/abox.ttl",
    review_path: str = "data/review.ttl",
) -> Tuple[World, "object"]:
    """새 World를 만들고 ABox + Review TTL 파일을 같은 온톨로지로 로드한다.

    owlready2 는 Turtle 을 직접 파싱하지 못하므로, rdflib 으로 두 .ttl 을 한 그래프로
    합친 뒤 RDF/XML 로 변환하여 owlready2 에 넘긴다.

    Returns
    -------
    (world, onto)
        world : owlready2.World
        onto  : 단일 온톨로지 객체 (mall: 네임스페이스). onto.Product, onto.Review,
                onto.hasName, onto.hasPrice, onto.hasRating, onto.hasReview,
                onto.belongsToCategory 등을 통해 클래스/속성에 접근할 수 있다.
    """
    import rdflib  # 런타임 의존성 (notebook 환경에는 사실상 항상 있음)

    if not os.path.exists(abox_path):
        raise FileNotFoundError(f"ABox 파일을 찾을 수 없습니다: {abox_path}")

    g = rdflib.Graph()
    g.parse(abox_path, format="turtle")
    if review_path and os.path.exists(review_path):
        g.parse(review_path, format="turtle")

    _strip_buggy_disjoint_axiom(g)

    rdfxml = g.serialize(format="xml")
    if isinstance(rdfxml, str):
        rdfxml = rdfxml.encode("utf-8")

    world = World()
    onto = world.get_ontology(MALL_IRI).load(fileobj=io.BytesIO(rdfxml))
    return world, onto


_HEAD_ATOM_RE = re.compile(r"(\w+)\s*\(([^)]+)\)")


def _ensure_head_entities(onto, swrl_text: str) -> None:
    """SWRL head 에 등장하는 클래스/속성 심볼이 없으면 즉석에서 만든다.

    owlready2 의 `Imp.set_as_rule` 은 head 심볼을 호출 시점에 lookup 하므로,
    파서가 모르는 이름이 들어 있으면 파싱이 실패한다. 이 함수는 head 만 훑어
    부족한 심볼을 lazy 로 선언해 둔다 — 클래스 원자(인자 1개) 는
    `onto.Product` 의 서브클래스로, 속성 원자(인자 2개) 는 ObjectProperty 로.

    덕분에 학습자가 보는 흐름은 다음과 같다:
        - ABox 로드 시점에 HighRated/BudgetFriendly 같은 파생 클래스는 존재하지 않음
        - `add_rule(...)` 호출이 곧 그 head 클래스를 온톨로지에 도입하는 행위
        - Pellet 추론은 비어 있던 그 클래스의 멤버를 채워 넣음
    """
    if "->" not in swrl_text:
        return
    head = swrl_text.split("->", 1)[1]
    for sym, args_str in _HEAD_ATOM_RE.findall(head):
        if onto[sym] is not None:
            continue
        n_args = len([a for a in args_str.split(",") if a.strip()])
        with onto:
            if n_args == 1:
                types.new_class(sym, (onto.Product,))
            elif n_args == 2:
                types.new_class(sym, (ObjectProperty,))


def add_rule(onto, name: str, swrl_text: str) -> Optional[Imp]:
    """SWRL 규칙을 등록하는 얇은 래퍼.

    rule head 에 처음 등장하는 클래스/속성은 `_ensure_head_entities` 가 자동
    선언한다 — 사전 선언 리스트가 없어도, 룰을 추가하는 행위 자체로 새 파생
    클래스가 온톨로지에 도입된다. 실패 시 입력 SWRL 과 에러를 함께 출력한다.
    """
    try:
        _ensure_head_entities(onto, swrl_text)
        with onto:
            rule = Imp()
            rule.set_as_rule(swrl_text)
        print(f"✓ Rule registered: {name}")
        return rule
    except Exception as e:  # pragma: no cover - 학습자 디버깅 용
        print(f"✗ Rule failed: {name}")
        print(f"  SWRL : {swrl_text}")
        print(f"  Error: {type(e).__name__}: {e}")
        return None


def run_reasoner(world, infer_property_values: bool = True) -> None:
    """Pellet 추론기를 실행한다.

    Pellet 은 SWRL 빌트인(swrlb:greaterThan 등)을 지원한다.
    HermiT 는 기본 owlready2 빌드에서 SWRL 빌트인 실행이 불안정하므로
    이 실습에서는 Pellet 을 사용한다.
    """
    print("\U0001F9E0 Reasoner 시작 (Pellet)...")
    t0 = time.time()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            sync_reasoner_pellet(
                world,
                infer_property_values=infer_property_values,
                debug=0,
            )
    except FileNotFoundError as e:
        print("✗ Pellet 실행 실패 — Java(JDK 8+) 가 설치되어 있는지 확인하세요.")
        raise e
    elapsed = time.time() - t0
    print(f"\U0001F9E0 Reasoner finished in {elapsed:.2f}s")


def show_class_members(onto, class_name: str, limit: int = 20) -> None:
    """주어진 클래스에 속한 인스턴스를 이름/가격과 함께 출력한다."""
    cls = onto[class_name]
    if cls is None:
        print(f"⚠️  '{class_name}' 클래스를 찾을 수 없습니다.")
        return

    members = list(cls.instances())
    print(f"\U0001F4E6 {class_name} ({len(members)}개)")
    if not members:
        print("   (해당 클래스에 속한 인스턴스가 없습니다)")
        return

    for p in members[:limit]:
        name = _first(getattr(p, "hasName", None)) or p.name
        price = _first(getattr(p, "hasPrice", None))
        if price is not None:
            print(f"   - {name}  ({price:,.0f}원)")
        else:
            print(f"   - {name}")
    if len(members) > limit:
        print(f"   ... 외 {len(members) - limit}개 더")


def show_recommendations(onto, target_user_individual_name: str) -> None:
    """recommendedFor(?p, <user>) 로 추천된 상품 목록을 출력한다."""
    user = onto[target_user_individual_name]
    if user is None:
        print(f"⚠️  '{target_user_individual_name}' 개체를 찾을 수 없습니다.")
        return

    products = []
    Product = onto["Product"]
    if Product is None:
        return
    for p in Product.instances():
        rec = getattr(p, "recommendedFor", []) or []
        if user in rec:
            products.append(p)

    print(f"\U0001F381 {target_user_individual_name} 추천 상품 ({len(products)}개)")
    for p in products[:30]:
        name = _first(getattr(p, "hasName", None)) or p.name
        price = _first(getattr(p, "hasPrice", None))
        if price is not None:
            print(f"   - {name}  ({price:,.0f}원)")
        else:
            print(f"   - {name}")
    if len(products) > 30:
        print(f"   ... 외 {len(products) - 30}개 더")


def summarize_inferences(onto, products: Optional[Iterable] = None):
    """주요 추론 클래스 소속 여부를 표로 요약한다.

    Returns: pandas.DataFrame
    """
    if pd is None:
        raise RuntimeError("pandas 가 필요합니다. `pip install pandas` 후 다시 실행하세요.")

    Product = onto["Product"]
    if products is None:
        products = list(Product.instances())

    derived_classes = [
        "HighRated", "LowRated", "BudgetFriendly",
        "PremiumProduct", "MidRange", "PriceAnomaly",
        "SuspiciousReviewProduct", "StudentFriendly",
        "Professional", "WorthChecking", "BestDeal",
    ]
    cls_objs = {n: onto[n] for n in derived_classes}

    rows = []
    for p in products:
        name = _first(getattr(p, "hasName", None)) or p.name
        price = _first(getattr(p, "hasPrice", None))
        ratings = [
            _first(getattr(r, "hasRating", None))
            for r in (getattr(p, "hasReview", []) or [])
        ]
        ratings = [r for r in ratings if r is not None]
        avg = round(sum(ratings) / len(ratings), 2) if ratings else None

        row = {"상품명": name, "가격": price, "평균평점": avg}
        for cn in derived_classes:
            cls = cls_objs.get(cn)
            row[cn] = bool(cls is not None and cls in p.is_a)
        rows.append(row)

    df = pd.DataFrame(rows)
    return df


def _strip_buggy_disjoint_axiom(g) -> None:
    """abox.ttl 의 AllDisjointClasses(Electronics, Fashion, Food, Product) 축약을 제거한다.

    Electronics 등은 Product 의 서브클래스인데 같은 disjoint 그룹에 들어있어
    Pellet 이 'Inconsistent ontology' 로 거부한다. SWRL 실습 목적상 이 축약은
    무해하게 제거해도 강의 흐름에 영향이 없다.
    """
    import rdflib
    OWL = rdflib.namespace.OWL
    RDF = rdflib.namespace.RDF
    bad_nodes = []
    for s in g.subjects(RDF.type, OWL.AllDisjointClasses):
        bad_nodes.append(s)
    for n in bad_nodes:
        # 멤버 리스트(컬렉션)도 함께 제거
        for _, _, lst_head in g.triples((n, OWL.members, None)):
            _drop_rdf_collection(g, lst_head)
        g.remove((n, None, None))
        g.remove((None, None, n))


def _drop_rdf_collection(g, head) -> None:
    """RDF 컬렉션(rdf:first/rdf:rest 체인)을 통째로 삭제."""
    import rdflib
    RDF = rdflib.namespace.RDF
    cur = head
    while cur and cur != RDF.nil:
        nxt = next(g.objects(cur, RDF.rest), None)
        g.remove((cur, None, None))
        cur = nxt


# --------------------------- 공용 유틸 ---------------------------

def first(value):
    """owlready2 속성 값을 단일 값으로 안전하게 좁힌다.

    FunctionalProperty 는 단일값(float/int/str)을, 그 외는 리스트를 반환하기 때문에
    노트북에서 `(p.hasName or [None])[0]` 같은 패턴 대신 `first(p.hasName)` 으로 통일한다.
    """
    if value is None:
        return None
    if isinstance(value, list):
        return value[0] if value else None
    return value


# 하위 호환을 위한 별칭
_first = first
