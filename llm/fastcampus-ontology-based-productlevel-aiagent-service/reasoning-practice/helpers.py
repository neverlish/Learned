"""복합 추론 실습용 rdflib 헬퍼.

이 모듈은 ``data/abox_inferred.ttl`` (bake_inference.py 결과물) 을 직접 로드하여
rdflib SPARQL 로 질의하기 위한 보일러플레이트를 모아둡니다.

설계 의도:
    - Java 가 필요 없습니다 (rdflib pure-python).
    - SWRL 14 룰 결과(HighRated, BestDeal 등)는 이미 ttl 안에 도출 트리플로
      박혀 있으므로 SPARQL 패턴이 그대로 매칭됩니다.
"""

from __future__ import annotations

import os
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
USER_IRI = "https://fastcampus.co.kr/data_online_ontology2/user/"

MALL = Namespace(MALL_IRI)
CAT = Namespace(CAT_IRI)
USER_NS = Namespace(USER_IRI)


def load_inferred_graph(path: str = "data/abox_inferred.ttl") -> Graph:
    """``abox_inferred.ttl`` 을 로드하고 prefix 를 등록합니다.

    파일이 없으면 안내 메시지와 함께 FileNotFoundError 를 발생시킵니다.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"추론 결과 파일을 찾을 수 없습니다: {path}\n"
            f"먼저 `python bake_inference.py` 를 실행하여 영속화하세요."
        )

    g = Graph()
    g.parse(path, format="turtle")
    g.bind("mall", MALL)
    g.bind("cat", CAT)
    g.bind("user", USER_NS)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("owl", OWL)
    g.bind("xsd", XSD)
    return g


def run_query(g: Graph, sparql_text: str, limit: int = 10) -> list[dict]:
    """SPARQL 을 실행하여 각 행을 dict 로 정규화합니다.

    ``limit`` 은 시그니처 일관성을 위한 인자이며 실제 LIMIT 은 SPARQL 문자열에
    포함하는 것이 권장됩니다. 본 헬퍼는 SELECT/CONSTRUCT 모두를 처리합니다.
    """
    results = g.query(sparql_text)

    # CONSTRUCT 결과는 트리플 그래프이므로 별도 정규화
    if results.type == "CONSTRUCT":
        rows: list[dict] = []
        for s, p, o in results.graph:  # type: ignore[attr-defined]
            rows.append({
                "subject": _normalize(g, s),
                "predicate": _normalize(g, p),
                "object": _normalize(g, o),
            })
        return rows

    rows = []
    for row in results:
        d: dict[str, Any] = {}
        for var in results.vars or []:
            value = row[var]
            d[str(var)] = _normalize(g, value)
        rows.append(d)
    return rows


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
