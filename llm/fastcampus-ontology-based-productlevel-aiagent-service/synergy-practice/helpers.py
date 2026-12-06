"""SPARQL × SQL 시너지 실습용 헬퍼.

이 모듈은 두 저장소(SQLite + rdflib Graph) 보일러플레이트와 결합 패턴
헬퍼(``sparql_with_values``, ``sql_with_in``)를 모아둡니다.

설계 의도:
    - rdflib pure-python (Java 불필요).
    - sqlite3 표준 라이브러리만 사용.
    - sparql-practice / reasoning-practice 의 출력 인터페이스(``print_table``,
      ``pretty_sparql``) 와 동일하게 유지하여 학습 부담을 줄입니다.
"""

from __future__ import annotations

import os
import sqlite3
import textwrap
from typing import Any, Iterable, Optional

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None

import rdflib
from rdflib import Graph, Namespace
from rdflib.namespace import OWL, RDF, RDFS, XSD


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
CAT_IRI = "https://fastcampus.co.kr/data_online_ontology2/category/"
PRODUCT_IRI = "https://fastcampus.co.kr/data_online_ontology2/product/"

MALL = Namespace(MALL_IRI)
CAT = Namespace(CAT_IRI)


# --------------------------- 그래프 / DB 로드 ---------------------------


def load_graph(path: str = "data/abox.ttl") -> Graph:
    """ABox 만 단독 로드합니다 (review.ttl 은 사용하지 않습니다 --- DB 로 이전됨)."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"ABox 파일을 찾을 수 없습니다: {path}")

    g = Graph()
    g.parse(path, format="turtle")
    g.bind("mall", MALL)
    g.bind("cat", CAT)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("owl", OWL)
    g.bind("xsd", XSD)
    return g


def open_db(path: str = "data/tiny_mall.db") -> sqlite3.Connection:
    """SQLite 핸들을 ``sqlite3.Row`` factory 로 열어 반환합니다."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"DB 파일을 찾을 수 없습니다: {path}")
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------- 쿼리 실행 ---------------------------


def run_sql(
    conn: sqlite3.Connection,
    sql_text: str,
    params: Optional[Iterable[Any]] = None,
    limit: int = 15,
) -> list[dict]:
    """SQL 을 실행하여 각 행을 dict 로 정규화합니다.

    ``limit`` 은 시그니처 일관성을 위한 인자이며 실제 LIMIT 은 SQL 문자열에
    포함하는 것이 권장됩니다.
    """
    cur = conn.execute(sql_text, tuple(params) if params else ())
    rows = [dict(r) for r in cur.fetchall()]
    return rows


def run_sparql(g: Graph, sparql_text: str, limit: int = 15) -> list[dict]:
    """SPARQL 을 실행하여 각 행을 dict 로 정규화합니다.

    sparql-practice / reasoning-practice 의 ``run_query`` 와 동일한 출력
    포맷을 갖습니다.
    """
    results = g.query(sparql_text)
    rows: list[dict] = []
    for row in results:
        d: dict[str, Any] = {}
        for var in results.vars or []:
            value = row[var]
            d[str(var)] = _normalize(g, value)
        rows.append(d)
    return rows


# --------------------------- 결합 패턴 헬퍼 ---------------------------


def sparql_with_values(
    g: Graph,
    template: str,
    ids: Iterable[int],
    var_name: str = "p",
) -> list[dict]:
    """SPARQL 템플릿의 ``%VALUES%`` 를 product IRI 리스트로 치환하여 실행합니다.

    예시 템플릿::

        SELECT ?p ?name WHERE {
          VALUES ?p { %VALUES% }
          ?p mall:hasName ?name .
        }

    ``ids`` 가 비어 있으면 빈 리스트를 반환합니다 (SPARQL 파싱 실패 방지).
    """
    id_list = list(ids)
    if not id_list:
        return []
    iri_tokens = " ".join(f"<{PRODUCT_IRI}{i}>" for i in id_list)
    final = template.replace("%VALUES%", iri_tokens)
    return run_sparql(g, final)


def sql_with_in(
    conn: sqlite3.Connection,
    template: str,
    ids: Iterable[int],
) -> list[dict]:
    """SQL 템플릿의 ``%IN%`` 을 placeholder ``?,?,?`` 로 치환하여 실행합니다.

    예시 템플릿::

        SELECT product_id, AVG(rating) AS avg_rating
        FROM reviews
        WHERE product_id IN (%IN%)
        GROUP BY product_id

    ``ids`` 가 비어 있으면 빈 리스트를 반환합니다.
    """
    id_list = [int(i) for i in ids]
    if not id_list:
        return []
    placeholders = ",".join("?" * len(id_list))
    final = template.replace("%IN%", placeholders)
    cur = conn.execute(final, id_list)
    return [dict(r) for r in cur.fetchall()]


# --------------------------- R2RML 머터리얼라이즈 ---------------------------


def materialize_reviews(conn, g, mall_iri="https://fastcampus.co.kr/data_online_ontology2/"):
    """SQLite reviews 테이블 행들을 R2RML 매핑 규칙에 따라
    rdflib Graph 에 직접 트리플로 추가합니다.

    이 함수는 외부 R2RML 엔진(Ontop, Morph-KGC) 의 핵심 동작을
    rdflib + sqlite3 만으로 재현합니다 --- 한 번의 호출이
    R2RML TriplesMap 한 개를 적용한 결과와 등가입니다.

    Parameters
    ----------
    conn : sqlite3.Connection
    g    : rdflib.Graph (이미 abox.ttl 등이 로드된 상태여도 OK)

    Returns
    -------
    int  추가된 트리플 수
    """
    from rdflib import URIRef, Literal
    from rdflib.namespace import RDF, XSD

    MALL = rdflib.Namespace(mall_iri)
    n_before = len(g)
    cur = conn.execute(
        "SELECT id, product_id, rating, comment FROM reviews"
    )
    for row in cur:
        s = URIRef(f"{mall_iri}review/{row['id']}")
        g.add((s, RDF.type, MALL.Review))
        g.add((s, MALL.hasRating,
               Literal(row['rating'], datatype=XSD.integer)))
        if row['comment']:
            g.add((s, MALL.hasComment, Literal(row['comment'])))
        g.add((s, MALL.reviewOf,
               URIRef(f"{mall_iri}product/{row['product_id']}")))
    return len(g) - n_before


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


def first(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, list):
        return value[0] if value else None
    return value
