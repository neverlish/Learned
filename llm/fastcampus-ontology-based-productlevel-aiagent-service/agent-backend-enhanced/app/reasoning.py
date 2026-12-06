"""Layer 1 --- Reasoning.

이 모듈은 ``IntentRequest`` 를 받아 ``RecommendationCandidates`` 를
산출합니다. 결정 logic 의 \"유일한 거주지\" 입니다.

설계 의도:
    - ``load_inferred_graph()`` 로 abox_inferred.ttl 을 한 번 로드.
    - 추론 시점에 ``materialize_reviews()`` 로 DB 의 reviews 를 graph 로
      주입 (★ 진입 1).
    - 페르소나에 따른 도출 클래스 (StudentFriendly / BudgetFriendly /
      HighRated / Electronics) 를 SPARQL 로 결합하여 후보 산출.
    - 후보별로 evidence (rules_fired / review_evidence / price_check) 채움.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

from . import dawn_friendly
from .schemas import (
    Candidate,
    Evidence,
    IntentRequest,
    RecommendationCandidates,
)


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
PRODUCT_IRI = MALL_IRI + "product/"

MALL = Namespace(MALL_IRI)


# 페르소나 -> 도출 클래스 + 기본 constraints 매핑
PERSONA_MAP: dict[str, dict[str, Any]] = {
    "student": {
        "ontology_class": "StudentUser",
        "matched_class": "StudentFriendly",
        "default_max_price": 1_000_000,
        "default_category": "노트북",
        "rules": ["BudgetFriendly", "HighRated", "StudentFriendly"],
    },
    "professional": {
        "ontology_class": "ProfessionalUser",
        "matched_class": "Electronics",
        "default_max_price": None,
        "default_category": "노트북",
        "rules": ["HighRated", "Electronics"],
    },
    "value_shopper": {
        "ontology_class": "ValueShopper",
        "matched_class": "BudgetFriendly",
        "default_max_price": 500_000,
        "default_category": None,
        "rules": ["BudgetFriendly", "HighRated"],
    },
    "general": {
        "ontology_class": "GeneralUser",
        # Electronics 는 너무 넓어 결과의 matched_class 가 항상 Electronics 로
        # 보입니다. HighRated (평점 4점 이상) 를 기본 매칭 클래스로 두어 자유
        # 입력 추천도 의미 있는 근거 (트리거 리뷰) 를 함께 노출합니다.
        "matched_class": "HighRated",
        "default_max_price": None,
        "default_category": None,
        "rules": ["HighRated"],
    },
    # 새벽 노트북: 가볍고 작고 배터리가 오래가는 휴대용 노트북 / 태블릿.
    # default_category 를 비워 두어 노트북과 태블릿이 모두 후보가 되도록 합니다.
    "dawn": {
        "ontology_class": "DawnUser",
        "matched_class": "DawnFriendly",
        "default_max_price": None,
        "default_category": None,
        "rules": ["DawnFriendly"],
    },
}


# --------------------------- 그래프 / DB 로드 ---------------------------


def load_inferred_graph(path: str | None = None) -> Graph:
    """추론 결과 ttl 을 로드합니다.

    abox_inferred.ttl 은 reasoning-practice 의 결과물로, SWRL 룰
    (HighRated, BudgetFriendly, StudentFriendly 등) 결과 트리플이
    이미 직접 박혀 있습니다.
    """
    if path is None:
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "data", "abox_inferred.ttl")

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"추론 결과 파일을 찾을 수 없습니다: {path}\n"
            f"data/abox_inferred.ttl 를 복사해 두었는지 확인하세요."
        )

    g = Graph()
    g.parse(path, format="turtle")
    g.bind("mall", MALL, replace=True)
    g.bind("rdf", RDF, replace=True)
    g.bind("rdfs", RDFS, replace=True)
    g.bind("owl", OWL, replace=True)
    g.bind("xsd", XSD, replace=True)

    # DawnFriendly 도출 분류를 startup 한 번에 머터리얼라이즈.
    # 이후 SPARQL 추천은 ``?p a mall:DawnFriendly`` 로 다른 도출 분류와 동일한
    # 패턴으로 사용할 수 있습니다 (정규식 파싱 비용은 startup 한 번만 지불).
    dawn_friendly.materialize_dawn_friendly(g)
    return g


def open_db(path: str | None = None) -> sqlite3.Connection:
    """SQLite 핸들을 ``sqlite3.Row`` factory 로 열어 반환합니다."""
    if path is None:
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "..", "data", "tiny_mall.db")

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"DB 파일을 찾을 수 없습니다: {path}\n"
            f"data/tiny_mall.db 를 복사해 두었는지 확인하세요."
        )
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------- ★ 진입 1: 리뷰 머터리얼라이즈 ---------------------------


def materialize_reviews(conn: sqlite3.Connection, g: Graph) -> int:
    """SQLite reviews 테이블 행들을 graph 에 트리플로 주입합니다.

    추론 시점에 \"최신\" 리뷰 데이터가 필요할 때 호출합니다.
    synergy-practice / xai-practice 의 동명 함수와 동일한 R2RML 패턴.

    Returns
    -------
    int   추가된 트리플 수
    """
    n_before = len(g)
    cur = conn.execute(
        "SELECT id, product_id, rating, comment FROM reviews"
    )
    for row in cur:
        s = URIRef(f"{MALL_IRI}review/{row['id']}")
        g.add((s, RDF.type, MALL.Review))
        g.add(
            (s, MALL.hasRating, Literal(row["rating"], datatype=XSD.integer))
        )
        if row["comment"]:
            g.add((s, MALL.hasComment, Literal(row["comment"])))
        product = URIRef(f"{PRODUCT_IRI}{row['product_id']}")
        g.add((s, MALL.reviewOf, product))
        g.add((product, MALL.hasReview, s))
    return len(g) - n_before


# --------------------------- 추천 ---------------------------


def _iri_to_int(value: Any) -> int:
    """rdflib URIRef / qname / 문자열에서 끝 정수만 추출합니다."""
    s = str(value)
    last_slash = s.rsplit("/", 1)[-1]
    last_colon = last_slash.rsplit(":", 1)[-1]
    return int(last_colon)


def _resolve_constraints(intent: IntentRequest) -> tuple[float | None, str | None]:
    """페르소나 기본값 + 사용자 constraints 를 병합합니다."""
    persona = intent.persona or "general"
    config = PERSONA_MAP.get(persona, PERSONA_MAP["general"])

    max_price = config["default_max_price"]
    category = config["default_category"]

    if intent.constraints is not None:
        if intent.constraints.max_price is not None:
            max_price = intent.constraints.max_price
        if intent.constraints.category is not None:
            category = intent.constraints.category
    return max_price, category


def _build_sparql(matched_class: str, max_price: float | None, category: str | None) -> str:
    """동적 FILTER 가 결합된 SPARQL 문자열을 생성합니다.

    ``mall:PriceAnomaly`` (비현실적 저가 / 가격 이상치) 로 분류된 상품은 모든
    추천 경로에서 제외합니다 --- 룰 베이스가 데이터 오류 가능성을 이미 표시해
    주었으므로 사용자에게는 노출하지 않습니다.
    """
    filters: list[str] = []
    if max_price is not None:
        filters.append(f"FILTER(?price <= {float(max_price)})")
    if category is not None:
        filters.append(f'FILTER(STR(?cname) = "{category}")')

    filter_block = "\n  ".join(filters)
    return f"""
PREFIX mall: <{MALL_IRI}>

SELECT ?p ?price WHERE {{
  ?p a mall:{matched_class} ;
     mall:hasPrice ?price ;
     mall:belongsToCategory ?cat .
  ?cat mall:hasCategoryName ?cname .
  FILTER NOT EXISTS {{ ?p a mall:PriceAnomaly }}
  {filter_block}
}}
ORDER BY ?price
LIMIT 20
"""


def _explain_high_rated(g: Graph, p_id: int) -> list[dict]:
    """HighRated 분류의 트리거 리뷰를 추출합니다."""
    p_iri = URIRef(f"{PRODUCT_IRI}{p_id}")
    sparql = f"""
    PREFIX mall: <{MALL_IRI}>

    SELECT ?r ?rating ?comment WHERE {{
      <{p_iri}> mall:hasReview ?r .
      ?r mall:hasRating ?rating .
      OPTIONAL {{ ?r mall:hasComment ?comment }}
      FILTER(?rating >= 4)
    }}
    ORDER BY DESC(?rating)
    LIMIT 5
    """
    results = g.query(sparql)
    out: list[dict] = []
    for row in results:
        out.append(
            {
                "review_id": _iri_to_int(row["r"]),
                "rating": int(str(row["rating"])),
                "comment": str(row["comment"]) if row["comment"] else None,
            }
        )
    return out


def recommend(
    g: Graph, conn: sqlite3.Connection, intent: IntentRequest
) -> RecommendationCandidates:
    """Layer 1 진입점.

    1. 페르소나 -> 도출 클래스 + 기본 constraints 결정
    2. ★ 진입 1: ``materialize_reviews`` 로 graph 신선화
    3. 동적 SPARQL 로 후보 product 산출
    4. 각 후보에 evidence 채워 ``RecommendationCandidates`` 반환
    """
    persona = intent.persona or "general"
    config = PERSONA_MAP.get(persona, PERSONA_MAP["general"])
    matched_class = config["matched_class"]
    rules = config["rules"]

    # ★ 진입 1: 리뷰는 DB 가 source of truth --- 추론 직전 graph 갱신
    materialize_reviews(conn, g)

    max_price, category = _resolve_constraints(intent)
    sparql = _build_sparql(matched_class, max_price, category)
    rows = g.query(sparql)

    items: list[Candidate] = []
    for row in rows:
        p_id = _iri_to_int(row["p"])
        price = float(str(row["price"]))

        if max_price is not None:
            price_check = (
                f"가격 {price:,.0f}원 <= 한도 {max_price:,.0f}원 충족"
            )
        else:
            price_check = f"가격 {price:,.0f}원 (제한 없음)"

        review_evidence: list[dict] = []
        if "HighRated" in rules:
            review_evidence = _explain_high_rated(g, p_id)

        items.append(
            Candidate(
                product_id=p_id,
                matched_class=matched_class,
                evidence=Evidence(
                    rules_fired=list(rules),
                    review_evidence=review_evidence,
                    price_check=price_check,
                ),
            )
        )

    return RecommendationCandidates(items=items, matched_persona=persona)
