"""Layer 2 --- Display.

이 모듈은 결정 logic 없이 product_id 만 받아 DB 에서 \"무엇이?\" 정보를
채우는 단순 lookup 만 담당합니다 (★ 진입 2).

설계 의도:
    - ``fetch_details`` 가 IN 절 파라미터 바인딩으로 일괄 조회.
    - ``fetch_explanation`` 이 단일 상품의 트리플 trace 를 반환.
    - 의사결정은 일절 하지 않습니다 --- 데이터 조회만.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from rdflib import Graph, URIRef

from .schemas import ProductDetail


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
PRODUCT_IRI = MALL_IRI + "product/"


# 카드 / 패널에 노출할 도출 분류 화이트리스트.
# 일반 클래스(Product / Review / Category)는 표시 가치가 낮아 제외합니다.
DERIVED_CLASSES: set[str] = {
    "HighRated",
    "LowRated",
    "BudgetFriendly",
    "MidRange",
    "PremiumProduct",
    "StudentFriendly",
    "Professional",
    "WorthChecking",
    "PriceAnomaly",
    "SuspiciousReviewProduct",
    "Electronics",
    "BestDeal",
    "DawnFriendly",
}


_SQL_PRODUCT_DETAIL = """
SELECT
  p.id        AS product_id,
  p.name      AS name,
  p.price     AS price,
  p.image_url AS image_url,
  COALESCE(c.name, '미분류') AS category,
  ROUND(AVG(r.rating), 2) AS rating_avg,
  COUNT(r.id) AS n_reviews
FROM products p
LEFT JOIN product_categories pc ON pc.product_id = p.id
LEFT JOIN categories c          ON c.id = pc.category_id
LEFT JOIN reviews r             ON r.product_id = p.id
WHERE p.id IN (%IN%)
GROUP BY p.id, p.name, p.price, p.image_url, c.name
"""


# 제품명 검색 시 의미 없는 한국어 동사 / 보조어 (브랜드 / 모델 토큰만 살리기 위함).
_NAME_SEARCH_STOPWORDS: set[str] = {
    "추천",
    "추천해줘",
    "추천해주세요",
    "찾아줘",
    "찾아주세요",
    "보여줘",
    "보여주세요",
    "사고싶어",
    "사고싶습니다",
    "사달래",
    "사줘",
    "원해",
    "원합니다",
    "주세요",
    "있어",
    "있나요",
    "어디",
    "어디에",
}


def search_products_by_name(
    conn: sqlite3.Connection,
    text: str,
    max_results: int = 20,
    min_token_len: int = 2,
) -> list[int]:
    """텍스트에서 의미 토큰을 추출해 ``products.name`` LIKE 검색.

    예: "그램 추천" -> ["그램"] -> ``name LIKE '%그램%'`` -> LG 그램 시리즈 매칭.
    여러 토큰은 ``AND`` 로 결합해 더 좁은 매칭을 시도합니다 (예: "맥북 프로" ->
    이름에 두 단어가 모두 포함된 상품).
    """
    if not text:
        return []

    raw = text.replace(",", " ").replace(".", " ").split()
    tokens = [
        t.strip() for t in raw
        if t.strip()
        and t.strip() not in _NAME_SEARCH_STOPWORDS
        and len(t.strip()) >= min_token_len
    ]
    if not tokens:
        return []

    where = " AND ".join(["name LIKE ?"] * len(tokens))
    params = [f"%{t}%" for t in tokens]
    sql = f"SELECT id FROM products WHERE {where} LIMIT {int(max_results)}"
    cur = conn.execute(sql, params)
    return [int(row[0]) for row in cur.fetchall()]


def fetch_classifications(
    graph: Graph, product_ids: list[int]
) -> dict[int, list[str]]:
    """ontology 그래프에서 product_id 들의 도출 분류 라벨을 모아 돌려줍니다.

    abox_inferred.ttl 에 박힌 ``rdf:type`` 트리플 중 ``DERIVED_CLASSES``
    화이트리스트와 일치하는 라벨만 추려냅니다.
    """
    out: dict[int, list[str]] = {pid: [] for pid in product_ids}
    if not product_ids:
        return out

    values = " ".join(f"<{PRODUCT_IRI}{pid}>" for pid in product_ids)
    sparql = f"""
    PREFIX mall: <{MALL_IRI}>
    SELECT ?p ?cls WHERE {{
      VALUES ?p {{ {values} }}
      ?p a ?cls .
      FILTER(STRSTARTS(STR(?cls), "{MALL_IRI}"))
    }}
    """
    for row in graph.query(sparql):
        pid_iri = str(row["p"])
        try:
            pid = int(pid_iri.replace(PRODUCT_IRI, ""))
        except ValueError:
            continue
        cls_short = str(row["cls"]).replace(MALL_IRI, "")
        if cls_short in DERIVED_CLASSES and cls_short not in out[pid]:
            out[pid].append(cls_short)

    # 일관된 순서 (사용자 시야에 안정적으로 보이도록)
    for pid in out:
        out[pid] = sorted(out[pid])
    return out


def fetch_details(
    conn: sqlite3.Connection,
    product_ids: list[int],
    graph: Graph | None = None,
) -> list[ProductDetail]:
    """★ 진입 2 --- product_id 들의 디스플레이 상세를 일괄 조회합니다.

    SQL ``IN`` 절을 placeholder ``?,?,?`` 로 안전 바인딩하여 SQL Injection
    위험 없이 N 개 상품을 한 번에 가져옵니다. ``graph`` 가 주어지면 ontology
    도출 분류 라벨을 ``classifications`` 필드에 함께 채웁니다.
    """
    if not product_ids:
        return []

    placeholders = ",".join("?" * len(product_ids))
    sql = _SQL_PRODUCT_DETAIL.replace("%IN%", placeholders)
    cur = conn.execute(sql, [int(i) for i in product_ids])

    out: list[ProductDetail] = []
    by_id: dict[int, ProductDetail] = {}
    for row in cur.fetchall():
        d = dict(row)
        # GROUP BY 가 카테고리 1개만 보장하므로 첫 행을 채택합니다.
        pid = int(d["product_id"])
        if pid in by_id:
            continue
        by_id[pid] = ProductDetail(
            product_id=pid,
            name=str(d["name"]),
            price=float(d["price"]),
            image_url=d["image_url"],
            category=str(d["category"] or "미분류"),
            rating_avg=float(d["rating_avg"]) if d["rating_avg"] is not None else None,
            n_reviews=int(d["n_reviews"] or 0),
        )

    # 입력 순서를 유지 (페르소나 SPARQL 의 ORDER BY 결과 보존)
    for pid in product_ids:
        if pid in by_id:
            out.append(by_id[pid])

    # graph 가 있으면 도출 분류를 enrich
    if graph is not None and out:
        cls_map = fetch_classifications(graph, [d.product_id for d in out])
        for d in out:
            d.classifications = cls_map.get(d.product_id, [])

    return out


def fetch_explanation(
    g: Graph, conn: sqlite3.Connection, product_id: int
) -> dict[str, Any]:
    """단일 상품의 분류 근거 trace 를 반환합니다.

    abox_inferred.ttl 에 박혀 있는 도출 클래스 (HighRated /
    BudgetFriendly / StudentFriendly / Electronics 등) 를 모두 추출하고,
    DB 평균 평점도 함께 보여줍니다.
    """
    p_iri = URIRef(f"{PRODUCT_IRI}{product_id}")

    sparql = f"""
    PREFIX mall: <{MALL_IRI}>

    SELECT ?cls WHERE {{
      <{p_iri}> a ?cls .
      FILTER(STRSTARTS(STR(?cls), "{MALL_IRI}"))
    }}
    """
    classes: list[str] = []
    for row in g.query(sparql):
        cls = str(row["cls"]).replace(MALL_IRI, "mall:")
        classes.append(cls)

    review_sparql = f"""
    PREFIX mall: <{MALL_IRI}>

    SELECT ?r ?rating ?comment WHERE {{
      <{p_iri}> mall:hasReview ?r .
      ?r mall:hasRating ?rating .
      OPTIONAL {{ ?r mall:hasComment ?comment }}
    }}
    ORDER BY DESC(?rating)
    LIMIT 5
    """
    reviews: list[dict] = []
    for row in g.query(review_sparql):
        reviews.append(
            {
                "rating": int(str(row["rating"])),
                "comment": str(row["comment"]) if row["comment"] else None,
            }
        )

    cur = conn.execute(
        "SELECT ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS n "
        "FROM reviews WHERE product_id = ?",
        (int(product_id),),
    )
    row = cur.fetchone()
    db_avg = float(row["avg_rating"]) if row and row["avg_rating"] is not None else None
    db_count = int(row["n"]) if row else 0

    return {
        "product_id": int(product_id),
        "matched_classes": classes,
        "review_evidence": reviews,
        "db_avg_rating": db_avg,
        "db_review_count": db_count,
    }
