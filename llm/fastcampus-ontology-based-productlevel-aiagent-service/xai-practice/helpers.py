"""XAI 실습용 rdflib + sqlite3 헬퍼.

이 모듈은 reasoning-practice 의 ``data/abox_inferred.ttl`` (SWRL 14 룰 결과가
이미 직접 트리플로 박혀 있음) 과 synergy-practice 의 ``data/tiny_mall.db``
(reviews 90 행이 시드된 상태) 를 그대로 가져와 \"근거 추적\" 도구로
재활용합니다.

설계 의도:
    - rdflib pure-python (Java 불필요).
    - sqlite3 표준 라이브러리만 사용.
    - sparql-practice / reasoning-practice / synergy-practice 의 출력
      인터페이스 (``print_table``, ``pretty_sparql``) 와 동일하게 유지하여
      학습 부담을 줄입니다.
    - 추가로 다섯 가지 ``explain_*`` / ``trace_*`` / ``counterfactual_*``
      함수가 결론에 도달한 트리플·규칙·경로를 반환합니다.
"""

from __future__ import annotations

import os
import sqlite3
import textwrap
from collections import deque
from typing import Any, Iterable, Optional

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None

import rdflib
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
CAT_IRI = "https://fastcampus.co.kr/data_online_ontology2/category/"
PRODUCT_IRI = "https://fastcampus.co.kr/data_online_ontology2/product/"
REVIEW_IRI = "https://fastcampus.co.kr/data_online_ontology2/review/"
USER_IRI = "https://fastcampus.co.kr/data_online_ontology2/user/"

MALL = Namespace(MALL_IRI)
CAT = Namespace(CAT_IRI)
USER_NS = Namespace(USER_IRI)


# 페르소나 별 조건 정의 (체크리스트 형태)
PERSONA_RULES = {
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


# --------------------------- 그래프 / DB 로드 ---------------------------


def load_graph(path: str = "data/abox_inferred.ttl") -> Graph:
    """추론 결과 ttl 을 로드합니다.

    abox_inferred.ttl 은 reasoning-practice 의 결과물로, SWRL 14 룰 (HighRated,
    BudgetFriendly, StudentFriendly 등) 의 결과 트리플이 이미 직접 박혀 있습니다.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"추론 결과 파일을 찾을 수 없습니다: {path}\n"
            f"reasoning-practice/data/abox_inferred.ttl 을 복사해 두었는지 확인하세요."
        )

    g = Graph()
    g.parse(path, format="turtle")
    g.bind("mall", MALL, replace=True)
    g.bind("cat", CAT, replace=True)
    g.bind("user", USER_NS, replace=True)
    g.bind("product", Namespace(PRODUCT_IRI), replace=True)
    g.bind("review", Namespace(REVIEW_IRI), replace=True)
    g.bind("rdf", RDF, replace=True)
    g.bind("rdfs", RDFS, replace=True)
    g.bind("owl", OWL, replace=True)
    g.bind("xsd", XSD, replace=True)
    return g


def open_db(path: str = "data/tiny_mall.db") -> sqlite3.Connection:
    """SQLite 핸들을 ``sqlite3.Row`` factory 로 열어 반환합니다."""
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"DB 파일을 찾을 수 없습니다: {path}\n"
            f"synergy-practice/data/tiny_mall.db 를 복사해 두었는지 확인하세요."
        )
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------- 쿼리 실행 ---------------------------


def run_sparql(g: Graph, sparql_text: str, limit: int = 15) -> list[dict]:
    """SPARQL 을 실행하여 각 행을 dict 로 정규화합니다."""
    results = g.query(sparql_text)
    rows: list[dict] = []
    for row in results:
        d: dict[str, Any] = {}
        for var in results.vars or []:
            value = row[var]
            d[str(var)] = _normalize(g, value)
        rows.append(d)
    return rows


def run_sql(
    conn: sqlite3.Connection,
    sql_text: str,
    params: Optional[Iterable[Any]] = None,
    limit: int = 15,
) -> list[dict]:
    """SQL 을 실행하여 각 행을 dict 로 정규화합니다."""
    cur = conn.execute(sql_text, tuple(params) if params else ())
    rows = [dict(r) for r in cur.fetchall()]
    return rows


# --------------------------- 출력 유틸 ---------------------------


def print_table(
    rows: list[dict],
    headers: Optional[list[str]] = None,
    max_rows: int = 15,
) -> None:
    """결과 행을 표 형태로 출력합니다."""
    if not rows:
        print("  (결과 없음)")
        return

    if headers is None:
        headers = list(rows[0].keys())

    if pd is not None:
        df = pd.DataFrame(rows, columns=headers)
        if len(df) > max_rows:
            print(df.head(max_rows).to_string(index=False))
            print(f"  ... 외 {len(df) - max_rows} 행 더 (총 {len(df)} 행)")
        else:
            print(df.to_string(index=False))
            print(f"  -> 총 {len(df)} 행")
        return

    widths = {h: max(len(h), *(len(str(r.get(h, ""))) for r in rows)) for h in headers}
    line = "  " + "  ".join(h.ljust(widths[h]) for h in headers)
    print(line)
    print("  " + "  ".join("-" * widths[h] for h in headers))
    for r in rows[:max_rows]:
        print("  " + "  ".join(str(r.get(h, "")).ljust(widths[h]) for h in headers))
    if len(rows) > max_rows:
        print(f"  ... 외 {len(rows) - max_rows} 행 더 (총 {len(rows)} 행)")
    else:
        print(f"  -> 총 {len(rows)} 행")


def pretty_sparql(sparql_text: str) -> None:
    """SPARQL 문자열을 들여쓰기 보존 출력합니다."""
    text = textwrap.dedent(sparql_text).strip()
    bar = "  " + "─" * 60
    print(bar)
    for line in text.splitlines():
        print(f"  {line}")
    print(bar)


def pretty_sql(sql_text: str) -> None:
    """SQL 문자열을 들여쓰기 보존 출력합니다."""
    text = textwrap.dedent(sql_text).strip()
    bar = "  " + "─" * 60
    print(bar)
    for line in text.splitlines():
        print(f"  {line}")
    print(bar)


# --------------------------- 내부 유틸 ---------------------------


def _normalize(g: Graph, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, rdflib.Literal):
        return value.toPython()
    if isinstance(value, rdflib.URIRef):
        try:
            return g.namespace_manager.qname(value)
        except Exception:
            return str(value)
    return str(value)


def _product_iri(p_id: int) -> URIRef:
    return URIRef(f"{PRODUCT_IRI}{p_id}")


def _iri_tail(iri: str) -> str:
    """``mall:product/3`` 또는 full IRI 에서 끝 토큰을 추출합니다."""
    s = str(iri)
    last_slash = s.rsplit("/", 1)[-1]
    last_colon = last_slash.rsplit(":", 1)[-1]
    return last_colon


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


# --------------------------- explain_high_rated ---------------------------


SPARQL_HIGH_RATED_EVIDENCE = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

SELECT ?r ?rating ?comment WHERE {
  ?p mall:hasReview ?r .
  ?r mall:hasRating ?rating .
  OPTIONAL { ?r mall:hasComment ?comment }
  FILTER(?rating >= 4)
}
ORDER BY DESC(?rating)
"""


def explain_high_rated(g: Graph, p_id: int) -> list[dict]:
    """HighRated 분류의 근거 리뷰 목록을 추출합니다.

    SWRL 룰 ``Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s)
    ^ swrlb:greaterThanOrEqual(?s, 4) -> HighRated(?p)`` 가 발화한
    바인딩 (?r, ?s) 을 그대로 추출하여 \"분류 근거\" 로 반환합니다.

    Returns
    -------
    list[dict]   각 dict 는 ``review`` (qname), ``rating`` (int),
                 ``comment`` (str | None) 키를 갖습니다.
    """
    p_iri = _product_iri(p_id)
    q = SPARQL_HIGH_RATED_EVIDENCE.replace("?p ", f"<{p_iri}> ")
    rows = run_sparql(g, q)
    return [
        {
            "review": r["r"],
            "rating": int(r["rating"]) if r["rating"] is not None else None,
            "comment": r.get("comment"),
        }
        for r in rows
    ]


# --------------------------- explain_student_friendly ---------------------------


def explain_student_friendly(g: Graph, conn: sqlite3.Connection, p_id: int) -> dict:
    """StudentFriendly = HighRated ∩ BudgetFriendly 의 두 조건 충족 증거를 모읍니다.

    swrl_rules.py 의 룰 ``BudgetFriendly(?p) ^ HighRated(?p) -> StudentFriendly(?p)``
    가 발화한 근거를 분해하여 각 조건의 만족 증거를 함께 반환합니다.

    Returns
    -------
    dict   ``product``, ``name``, ``price``, ``high_rated``, ``budget_friendly``,
           ``conclusion`` 키를 갖습니다. 각 조건은 충족 여부 + 구체 근거를
           함께 표현합니다.
    """
    p_iri = _product_iri(p_id)
    name = _product_name(g, p_iri)
    price = _product_price(g, p_iri)

    # HighRated 근거: 평점 4점 이상 리뷰
    review_evidence = explain_high_rated(g, p_id)
    is_high_rated = len(review_evidence) > 0

    # BudgetFriendly 근거: 가격 100만원 이하
    threshold = 1_000_000
    is_budget = price is not None and price <= threshold

    # DB 측 평점 평균 (보조 증거)
    cur = conn.execute(
        "SELECT ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS n_reviews "
        "FROM reviews WHERE product_id = ?",
        (p_id,),
    )
    db_row = cur.fetchone()
    db_avg = db_row["avg_rating"] if db_row else None
    db_count = int(db_row["n_reviews"]) if db_row else 0

    conclusion = (
        "StudentFriendly 충족 (두 조건 동시 만족)"
        if (is_high_rated and is_budget)
        else "StudentFriendly 미충족"
    )

    return {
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
    """페르소나별 조건 체크리스트를 만들어 매칭 근거를 반환합니다.

    페르소나는 ``PERSONA_RULES`` 에서 정의 (학생 / 전문가 / 선물).
    각 조건은 ``ok`` (bool) 와 ``detail`` 두 키를 갖는 dict 로 표현되어
    \"왜 매칭되었는가 / 어디서 빠졌는가\" 를 한눈에 보여줍니다.
    """
    if persona not in PERSONA_RULES:
        raise ValueError(
            f"알 수 없는 페르소나: {persona}. 가능: {list(PERSONA_RULES)}"
        )

    rule = PERSONA_RULES[persona]
    p_iri = _product_iri(p_id)
    name = _product_name(g, p_iri)
    price = _product_price(g, p_iri)
    cname = _category_name(g, p_iri)

    # 카테고리 체크
    cat_ok = cname == rule["category"]
    cat_detail = (
        f"카테고리 = {cname} (기대: {rule['category']})"
        if cname
        else "카테고리 정보 없음"
    )

    # 가격 체크
    if rule["max_price"] is None:
        price_ok = True
        price_detail = f"가격 제한 없음 (현재 {price})"
    else:
        price_ok = price is not None and price <= rule["max_price"]
        price_detail = (
            f"가격 {price:,.0f}원 ≤ {rule['max_price']:,}원"
            if price_ok and price is not None
            else f"가격 {price:,.0f}원 > {rule['max_price']:,}원 (초과)"
            if price is not None
            else "가격 정보 없음"
        )

    # 평점 체크 (HighRated 근거 재활용)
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
    """두 노드 사이 그래프 경로를 BFS 로 찾습니다.

    각 단계는 ``(predicate_qname, target_qname)`` 튜플로 반환됩니다.
    무방향 (forward + backward) 으로 탐색하므로 \"같은 카테고리\" 같은
    공유 노드도 발견됩니다.

    Parameters
    ----------
    a_iri, b_iri : str   출발/도착 노드 (full IRI 또는 qname).
    max_depth    : int   최대 hop 수 (기본 3).

    Returns
    -------
    list[tuple]  ``(predicate, target)`` 시퀀스. 첫 원소의 source 는 a, 마지막
                 원소의 target 은 b. 경로가 없으면 빈 리스트.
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

        # forward: current --p--> next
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

        # backward: prev --p--> current  (현재 노드를 통해 도달 가능한 형제)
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
    return URIRef(s)


# --------------------------- counterfactual_price ---------------------------


def counterfactual_price(g: Graph, p_id: int, new_price: float) -> dict:
    """가격을 가상 변경한 뒤 분류 결과 변화를 비교합니다.

    원본 그래프는 변형하지 않습니다 --- 임시 그래프 복사본에서 실험하고
    원래 그래프는 그대로 두어 다음 step 에 영향이 없도록 합니다.

    Returns
    -------
    dict   ``original`` / ``counterfactual`` 두 분류 스냅샷 + ``flipped`` 필드
           (StudentFriendly 분류 변화 여부).
    """
    p_iri = _product_iri(p_id)
    name = _product_name(g, p_iri)

    before = _classify_snapshot(g, p_iri)

    # 임시 그래프 복사
    g_copy = Graph()
    for triple in g:
        g_copy.add(triple)
    for px, ns in g.namespace_manager.namespaces():
        g_copy.bind(px, ns, replace=True)

    # 가격 트리플 교체
    g_copy.remove((p_iri, MALL.hasPrice, None))
    g_copy.add((p_iri, MALL.hasPrice, Literal(float(new_price))))

    # 가상 BudgetFriendly 재평가 (rdflib 는 SWRL 추론을 자동 수행하지 않으므로
    # 가격 임계값 1,000,000 으로 직접 판정)
    threshold = 1_000_000
    if new_price <= threshold:
        g_copy.add((p_iri, RDF.type, MALL.BudgetFriendly))
    else:
        g_copy.remove((p_iri, RDF.type, MALL.BudgetFriendly))

    # StudentFriendly 재평가: HighRated ∩ BudgetFriendly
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
            float(new_price) - before["price"] if before["price"] is not None else None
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


# --------------------------- 보조: 상품 메타 ---------------------------


def product_meta(g: Graph, p_id: int) -> dict:
    """상품 한 건의 이름·가격·카테고리·분류 라벨을 한 번에 가져옵니다."""
    p_iri = _product_iri(p_id)
    return {
        "product": f"product/{p_id}",
        "name": _product_name(g, p_iri),
        "price": _product_price(g, p_iri),
        "category": _category_name(g, p_iri),
        "high_rated": (p_iri, RDF.type, MALL.HighRated) in g,
        "budget_friendly": (p_iri, RDF.type, MALL.BudgetFriendly) in g,
        "student_friendly": (p_iri, RDF.type, MALL.StudentFriendly) in g,
    }
