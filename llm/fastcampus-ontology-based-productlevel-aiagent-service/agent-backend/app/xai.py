"""XAI 헬퍼 모듈 --- 추론 결과 그래프에서 \"왜 / 어떻게\" 근거를 추적합니다.

설계 의도
---------
- ``xai-practice/helpers.py`` 와 동일한 트리플·SPARQL·BFS 알고리즘을 그대로
  재사용하되, agent-backend 가 ``xai-practice`` 폴더에 의존하지 않도록 본 모듈에
  포팅하였습니다 (각 실습 폴더는 독립적으로 배포됩니다).
- ``app.state.graph`` 가 보관 중인 그래프를 입력으로 받으므로 본 모듈은
  파일 IO 를 수행하지 않습니다 (재로드 금지).
- 반사실 (counterfactual) 시뮬레이션은 그래프 복사본에서만 수행하여 원본
  그래프가 다음 호출에 영향을 주지 않도록 합니다.
"""

from __future__ import annotations

import sqlite3
from collections import deque
from typing import Any, Optional

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
CAT_IRI = "https://fastcampus.co.kr/data_online_ontology2/category/"
PRODUCT_IRI = "https://fastcampus.co.kr/data_online_ontology2/product/"
REVIEW_IRI = "https://fastcampus.co.kr/data_online_ontology2/review/"

MALL = Namespace(MALL_IRI)
CAT = Namespace(CAT_IRI)


# 페르소나별 조건 정의 (xai-practice/helpers.py 와 동일)
PERSONA_RULES: dict[str, dict[str, Any]] = {
    "학생": {
        "category": "노트북",
        "max_price": 1_000_000,
        "min_rating": 4,
        "label": "학생용 (가성비 노트북)",
    },
    "전문가": {
        "category": "노트북",
        "max_price": None,
        "min_rating": 4,
        "label": "전문가용 (고성능 노트북)",
    },
    "선물": {
        "category": "태블릿",
        "max_price": 500_000,
        "min_rating": 4,
        "label": "선물용 (가성비 태블릿)",
    },
}


# recommend.PERSONA_MAP 키 -> PERSONA_RULES 한국어 키 변환
PERSONA_KEY_MAP: dict[str, Optional[str]] = {
    "student": "학생",
    "professional": "전문가",
    "value_shopper": "선물",
    "general": None,
}


# --------------------------- 내부 유틸 ---------------------------


def _product_iri(p_id: int) -> URIRef:
    return URIRef(f"{PRODUCT_IRI}{p_id}")


def _normalize(g: Graph, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, Literal):
        return value.toPython()
    if isinstance(value, URIRef):
        try:
            return g.namespace_manager.qname(value)
        except Exception:
            return str(value)
    return str(value)


def _product_name(g: Graph, p_iri: URIRef) -> str:
    name = g.value(p_iri, MALL.hasName)
    return str(name) if name is not None else "(이름 없음)"


def _product_price(g: Graph, p_iri: URIRef) -> Optional[float]:
    price = g.value(p_iri, MALL.hasPrice)
    if price is None:
        return None
    try:
        return float(price.toPython())
    except Exception:
        return None


def _category_name(g: Graph, p_iri: URIRef) -> Optional[str]:
    cat_iri = g.value(p_iri, MALL.belongsToCategory)
    if cat_iri is None:
        return None
    cname = g.value(cat_iri, MALL.hasCategoryName)
    return str(cname) if cname is not None else None


def _to_uriref(g: Graph, value: str) -> URIRef:
    """qname (``mall:product/1``) 또는 full IRI 모두 URIRef 로 변환합니다."""
    s = str(value)
    if s.startswith("http://") or s.startswith("https://"):
        return URIRef(s)
    if ":" in s:
        prefix, suffix = s.split(":", 1)
        for px, ns in g.namespace_manager.namespaces():
            if px == prefix:
                return URIRef(str(ns) + suffix)
    # 보조: ``product/4`` 형태
    if "/" in s:
        return URIRef(f"{MALL_IRI}{s}")
    return URIRef(s)


# --------------------------- explain_high_rated ---------------------------


def explain_high_rated(g: Graph, p_id: int) -> list[dict]:
    """HighRated 분류의 트리거 리뷰 목록을 추출합니다.

    SWRL 룰 ``Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s)
    ^ swrlb:greaterThanOrEqual(?s, 4) -> HighRated(?p)`` 가 발화한 바인딩
    (?r, ?s) 을 그대로 추출하여 \"분류 근거\" 로 반환합니다.
    """
    p_iri = _product_iri(p_id)
    sparql = f"""
    PREFIX mall: <{MALL_IRI}>

    SELECT ?r ?rating ?comment WHERE {{
      <{p_iri}> mall:hasReview ?r .
      ?r mall:hasRating ?rating .
      OPTIONAL {{ ?r mall:hasComment ?comment }}
      FILTER(?rating >= 4)
    }}
    ORDER BY DESC(?rating)
    """
    out: list[dict] = []
    for row in g.query(sparql):
        out.append(
            {
                "review": _normalize(g, row["r"]),
                "rating": int(str(row["rating"])) if row["rating"] is not None else None,
                "comment": str(row["comment"]) if row["comment"] is not None else None,
            }
        )
    return out


# --------------------------- explain_student_friendly ---------------------------


def explain_student_friendly(
    g: Graph, conn: sqlite3.Connection, p_id: int
) -> dict:
    """StudentFriendly = HighRated ∩ BudgetFriendly 의 두 조건 충족 증거를 모읍니다."""
    p_iri = _product_iri(p_id)
    name = _product_name(g, p_iri)
    price = _product_price(g, p_iri)

    review_evidence = explain_high_rated(g, p_id)
    is_high_rated = len(review_evidence) > 0

    threshold = 1_000_000
    is_budget = price is not None and price <= threshold

    cur = conn.execute(
        "SELECT ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS n_reviews "
        "FROM reviews WHERE product_id = ?",
        (int(p_id),),
    )
    db_row = cur.fetchone()
    db_avg = db_row["avg_rating"] if db_row else None
    db_count = int(db_row["n_reviews"]) if db_row else 0

    satisfied = is_high_rated and is_budget
    conclusion = (
        "StudentFriendly 충족 (두 조건 동시 만족)"
        if satisfied
        else "StudentFriendly 미충족"
    )

    return {
        "satisfied": satisfied,
        "rule": "StudentFriendly ← HighRated ∧ BudgetFriendly",
        "product": f"product/{p_id}",
        "name": name,
        "price": price,
        "high_rated": {
            "satisfied": is_high_rated,
            "reviews": review_evidence,
            "db_avg_rating": db_avg,
            "db_review_count": db_count,
            "rule": "HighRated ← Product ∧ hasReview ∧ hasRating ≥ 4",
        },
        "budget_friendly": {
            "satisfied": is_budget,
            "price": price,
            "threshold": threshold,
            "rule": f"BudgetFriendly ← Product ∧ hasPrice ≤ {threshold:,}",
        },
        "conclusion": conclusion,
    }


# --------------------------- explain_persona_match ---------------------------


def explain_persona_match(
    g: Graph,
    conn: sqlite3.Connection,
    p_id: int,
    persona: str = "학생",
) -> dict:
    """페르소나별 조건 체크리스트를 만들어 매칭 근거를 반환합니다."""
    if persona not in PERSONA_RULES:
        raise ValueError(
            f"알 수 없는 페르소나입니다: {persona}. 가능: {list(PERSONA_RULES)}"
        )

    rule = PERSONA_RULES[persona]
    p_iri = _product_iri(p_id)
    name = _product_name(g, p_iri)
    price = _product_price(g, p_iri)
    cname = _category_name(g, p_iri)

    cat_ok = cname == rule["category"]
    cat_detail = (
        f"카테고리 = {cname} (기대: {rule['category']})"
        if cname
        else "카테고리 정보 없음"
    )

    if rule["max_price"] is None:
        price_ok = True
        price_detail = f"가격 제한 없음 (현재 {price})"
    else:
        price_ok = price is not None and price <= rule["max_price"]
        if price_ok and price is not None:
            price_detail = f"가격 {price:,.0f}원 ≤ {rule['max_price']:,}원"
        elif price is not None:
            price_detail = f"가격 {price:,.0f}원 > {rule['max_price']:,}원 (초과)"
        else:
            price_detail = "가격 정보 없음"

    review_evidence = explain_high_rated(g, p_id)
    rating_ok = len(review_evidence) > 0
    rating_detail = (
        f"평점 {rule['min_rating']}점 이상 리뷰 {len(review_evidence)}건 발견"
        if rating_ok
        else f"평점 {rule['min_rating']}점 이상 리뷰 없음"
    )

    checks = [
        {"항목": f"카테고리 = {rule['category']}", "ok": cat_ok, "detail": cat_detail},
        {
            "항목": (
                f"가격 ≤ {rule['max_price']:,}원"
                if rule["max_price"]
                else "가격 제한 없음"
            ),
            "ok": price_ok,
            "detail": price_detail,
        },
        {
            "항목": f"평점 ≥ {rule['min_rating']} (HighRated)",
            "ok": rating_ok,
            "detail": rating_detail,
        },
    ]

    matched = all(c["ok"] for c in checks)
    return {
        "product": f"product/{p_id}",
        "name": name,
        "persona": persona,
        "label": rule["label"],
        "checks": checks,
        "matched": matched,
        "conclusion": (
            f"{rule['label']} 모든 조건 충족"
            if matched
            else f"{rule['label']} 일부 조건 미충족"
        ),
    }


# --------------------------- trace_path ---------------------------


def trace_path(
    g: Graph,
    a_iri: str,
    b_iri: str,
    max_depth: int = 3,
) -> list[tuple]:
    """두 노드 사이의 그래프 경로를 BFS 로 찾습니다.

    각 단계는 ``(predicate_qname, target_qname, direction)`` 튜플로 반환됩니다.
    무방향 (forward + backward) 으로 탐색하므로 \"같은 카테고리\" 같은
    공유 노드도 발견됩니다.
    """
    a = _to_uriref(g, a_iri)
    b = _to_uriref(g, b_iri)
    if a == b:
        return []

    visited = {a}
    queue: deque = deque([(a, [])])

    while queue:
        current, path = queue.popleft()
        if len(path) >= max_depth:
            continue

        for p, o in g.predicate_objects(current):
            if not isinstance(o, URIRef):
                continue
            if o in visited:
                continue
            new_path = path + [(_normalize(g, p), _normalize(g, o), "→")]
            if o == b:
                return new_path
            visited.add(o)
            queue.append((o, new_path))

        for s, p in g.subject_predicates(current):
            if not isinstance(s, URIRef):
                continue
            if s in visited:
                continue
            new_path = path + [(_normalize(g, p), _normalize(g, s), "←")]
            if s == b:
                return new_path
            visited.add(s)
            queue.append((s, new_path))

    return []


# --------------------------- counterfactual_price ---------------------------


def counterfactual_price(g: Graph, p_id: int, new_price: float) -> dict:
    """가격을 가상 변경한 뒤 분류 결과 변화를 비교합니다.

    원본 그래프는 변형하지 않습니다 --- 임시 그래프 복사본에서 실험하고
    원래 그래프는 그대로 두어 다음 호출에 영향이 없도록 합니다.
    """
    p_iri = _product_iri(p_id)
    name = _product_name(g, p_iri)

    before = _classify_snapshot(g, p_iri)

    g_copy = Graph()
    for triple in g:
        g_copy.add(triple)
    for px, ns in g.namespace_manager.namespaces():
        g_copy.bind(px, ns, replace=True)

    g_copy.remove((p_iri, MALL.hasPrice, None))
    g_copy.add((p_iri, MALL.hasPrice, Literal(float(new_price))))

    threshold = 1_000_000
    if new_price <= threshold:
        g_copy.add((p_iri, RDF.type, MALL.BudgetFriendly))
    else:
        g_copy.remove((p_iri, RDF.type, MALL.BudgetFriendly))

    is_high = (p_iri, RDF.type, MALL.HighRated) in g_copy
    is_budget = (p_iri, RDF.type, MALL.BudgetFriendly) in g_copy
    if is_high and is_budget:
        g_copy.add((p_iri, RDF.type, MALL.StudentFriendly))
    else:
        g_copy.remove((p_iri, RDF.type, MALL.StudentFriendly))

    after = _classify_snapshot(g_copy, p_iri)
    after["price"] = float(new_price)

    flipped = before["student_friendly"] != after["student_friendly"]

    return {
        "product": f"product/{p_id}",
        "name": name,
        "original": before,
        "counterfactual": after,
        "flipped": flipped,
        "delta_price": (
            float(new_price) - before["price"]
            if before["price"] is not None
            else None
        ),
    }


def _classify_snapshot(g: Graph, p_iri: URIRef) -> dict:
    """한 상품의 분류 상태를 한 번에 스냅샷합니다."""
    return {
        "price": _product_price(g, p_iri),
        "high_rated": (p_iri, RDF.type, MALL.HighRated) in g,
        "budget_friendly": (p_iri, RDF.type, MALL.BudgetFriendly) in g,
        "student_friendly": (p_iri, RDF.type, MALL.StudentFriendly) in g,
    }


# --------------------------- subgraph 추출 ---------------------------


# streamlit-agraph 색상 팔레트
NODE_COLORS: dict[str, str] = {
    "product": "#E03131",
    "review": "#1971C2",
    "category": "#2F9E44",
    "class": "#9C36B5",
    "other": "#868E96",
}


# 핵심 술어만 그래프에 포함 (literal 술어와 노이즈 type 은 제외)
_INTERESTING_PREDICATES = {
    RDF.type,
    MALL.hasReview,
    MALL.belongsToCategory,
    MALL.reviewOf,
}
_NOISE_TYPES = {OWL.NamedIndividual, OWL.Thing}


def _classify_iri(iri: str) -> str:
    """IRI 의 prefix 로 노드 종류를 분류합니다."""
    s = str(iri)
    if s.startswith(PRODUCT_IRI):
        return "product"
    if s.startswith(REVIEW_IRI):
        return "review"
    if s.startswith(CAT_IRI):
        return "category"
    last = s.rsplit("/", 1)[-1]
    # mall:HighRated / mall:BudgetFriendly 같은 도출 클래스는 본체 namespace 끝에 박힙니다.
    if s.startswith(MALL_IRI) and last and not s.startswith(PRODUCT_IRI):
        # Class IRI 는 보통 끝 segment 가 PascalCase 이며 중간에 '/' 가 더 없습니다.
        if last and last[0].isupper():
            return "class"
    return "other"


def _node_label(g: Graph, iri: URIRef, kind: str) -> str:
    """노드 종류별 보기 좋은 라벨을 만듭니다."""
    s = str(iri)
    if kind == "product":
        name = g.value(iri, MALL.hasName)
        if name is not None:
            return str(name)
        return s.rsplit("/", 1)[-1]
    if kind == "review":
        rid = s.rsplit("/", 1)[-1]
        rating = g.value(iri, MALL.hasRating)
        if rating is not None:
            return f"리뷰 {rid} · {int(str(rating))}점"
        return f"리뷰 {rid}"
    if kind == "category":
        cname = g.value(iri, MALL.hasCategoryName)
        if cname is not None:
            return str(cname)
        return s.rsplit("/", 1)[-1]
    if kind == "class":
        return s.rsplit("/", 1)[-1]
    return s.rsplit("/", 1)[-1] or s


def _make_node(g: Graph, iri: URIRef, kind: str) -> dict:
    return {
        "id": _short_id(iri),
        "label": _node_label(g, iri, kind),
        "kind": kind,
        "color": NODE_COLORS.get(kind, NODE_COLORS["other"]),
    }


def _short_id(iri: Any) -> str:
    """``http://.../product/4`` -> ``product/4`` (UI 식별자용)."""
    s = str(iri)
    if s.startswith(PRODUCT_IRI):
        return f"product/{s[len(PRODUCT_IRI):]}"
    if s.startswith(REVIEW_IRI):
        return f"review/{s[len(REVIEW_IRI):]}"
    if s.startswith(CAT_IRI):
        return f"category/{s[len(CAT_IRI):]}"
    if s.startswith(MALL_IRI):
        return f"class/{s[len(MALL_IRI):]}"
    return s


def _predicate_qname(g: Graph, p: URIRef) -> str:
    try:
        return g.namespace_manager.qname(p)
    except Exception:
        return str(p)


def extract_subgraph(g: Graph, p_id: int) -> dict:
    """상품 한 건을 중심으로 한 1-hop 서브그래프를 streamlit-agraph 포맷으로 만듭니다.

    필터링 규칙
    -----------
    - rdf:type → owl:NamedIndividual / owl:Thing 은 노이즈로 보고 제외합니다.
    - hasReview 는 ``rating >= 4`` 인 트리거 리뷰만 포함하여 그래프를 집중시킵니다.
    - hasName / hasPrice 같은 리터럴 데이터 술어는 product 노드 라벨로 접어 넣습니다.
    - 노드 수는 ~25개로 캡합니다 (가독성).
    - 깊이는 1-hop 고정 --- 다중 hop 은 그래프가 시끄러워지므로 별도 엔드포인트가 필요합니다.
    """
    p_iri = _product_iri(p_id)
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    # 출발 노드 = 상품 자체
    nodes[_short_id(p_iri)] = _make_node(g, p_iri, "product")

    def _add_edge(s: URIRef, p: URIRef, o: URIRef) -> None:
        edges.append(
            {
                "source": _short_id(s),
                "target": _short_id(o),
                "label": _predicate_qname(g, p),
            }
        )

    # 1-hop forward 탐색
    for s, p, o in g.triples((p_iri, None, None)):
        if p not in _INTERESTING_PREDICATES:
            continue
        if not isinstance(o, URIRef):
            continue
        if p == RDF.type and o in _NOISE_TYPES:
            continue
        if p == MALL.hasReview:
            rating = g.value(o, MALL.hasRating)
            if rating is None:
                continue
            try:
                if int(str(rating)) < 4:
                    continue
            except Exception:
                continue
        kind = _classify_iri(str(o))
        oid = _short_id(o)
        if oid not in nodes:
            nodes[oid] = _make_node(g, o, kind)
        _add_edge(s, p, o)

    # 노드 수 캡 (~25)
    if len(nodes) > 25:
        product_id = _short_id(p_iri)
        kept: dict[str, dict] = {product_id: nodes[product_id]}
        # class 우선, 그 외에는 들어온 순서대로 20개 추가
        class_nodes = {
            k: v for k, v in nodes.items() if v["kind"] == "class" and k != product_id
        }
        kept.update(class_nodes)
        remaining_slots = 25 - len(kept)
        for k, v in nodes.items():
            if k in kept:
                continue
            if remaining_slots <= 0:
                break
            kept[k] = v
            remaining_slots -= 1
        kept_ids = set(kept.keys())
        edges = [e for e in edges if e["source"] in kept_ids and e["target"] in kept_ids]
        nodes = kept

    return {
        "nodes": list(nodes.values()),
        "edges": edges,
    }


# --------------------------- 통합 explanation ---------------------------


def build_explanation(
    g: Graph,
    conn: sqlite3.Connection,
    p_id: int,
    persona_key: Optional[str] = None,
    counterfactual_new_price: Optional[float] = None,
) -> dict:
    """``/xai/explain/{id}`` 엔드포인트가 반환하는 통합 응답을 빌드합니다.

    Parameters
    ----------
    persona_key
        ``recommend.PERSONA_MAP`` 키 (student / professional / value_shopper / general).
        ``None`` 또는 ``general`` 이면 ``persona_match`` 가 ``None`` 으로 빠집니다.
    counterfactual_new_price
        ``None`` 이면 ``counterfactual`` 이 ``None`` 으로 빠집니다.
    """
    p_iri = _product_iri(p_id)
    if not any(g.triples((p_iri, None, None))):
        # 상품을 찾을 수 없는 경우 호출자가 404 처리하도록 LookupError 를 던집니다.
        raise LookupError(f"product/{p_id} 가 그래프에 존재하지 않습니다.")
    name = _product_name(g, p_iri)

    price = _product_price(g, p_iri)

    student = explain_student_friendly(g, conn, p_id)
    high = student["high_rated"]

    persona_match: Optional[dict] = None
    if persona_key:
        ko = PERSONA_KEY_MAP.get(persona_key)
        if ko is not None:
            persona_match = explain_persona_match(g, conn, p_id, persona=ko)

    counterfactual: Optional[dict] = None
    if counterfactual_new_price is not None:
        counterfactual = counterfactual_price(g, p_id, float(counterfactual_new_price))

    return {
        "product_id": int(p_id),
        "name": name,
        "price": price,
        "high_rated": high,
        "student_friendly": student,
        "persona_match": persona_match,
        "counterfactual": counterfactual,
    }
