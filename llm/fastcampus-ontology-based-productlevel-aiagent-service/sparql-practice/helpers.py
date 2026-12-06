"""SPARQL 실습용 rdflib 헬퍼 모듈.

이 모듈은 rdflib 보일러플레이트(Graph 생성, 두 .ttl 병합 로드, 쿼리 실행,
결과 표 출력 등)를 한 곳에 모아두어 학습자가 SPARQL 문자열 자체에만
집중할 수 있도록 도와줍니다.

Java 가 필요하지 않습니다 --- rdflib 가 pure-python 으로 SPARQL 1.1 을
실행하기 때문에 설치 직후 바로 사용할 수 있습니다.
"""

from __future__ import annotations

import os
import textwrap
from typing import Any, Iterable, Optional

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None  # pandas 가 없을 경우의 안전장치

import rdflib
from rdflib import Graph, Namespace
from rdflib.namespace import RDF, RDFS, OWL, XSD


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
CAT_IRI = "https://fastcampus.co.kr/data_online_ontology2/category/"

MALL = Namespace(MALL_IRI)
CAT = Namespace(CAT_IRI)


def load_graph(
    abox_path: str = "data/abox.ttl",
    review_path: str = "data/review.ttl",
) -> Graph:
    """ABox + Review TTL 두 파일을 합쳐 단일 rdflib.Graph 로 반환합니다.

    네임스페이스 prefix (`mall:`, `cat:`) 를 함께 등록하여 SPARQL 문자열에서
    그대로 사용할 수 있도록 합니다.
    """
    if not os.path.exists(abox_path):
        raise FileNotFoundError(f"ABox 파일을 찾을 수 없습니다: {abox_path}")

    g = Graph()
    g.parse(abox_path, format="turtle")
    if review_path and os.path.exists(review_path):
        g.parse(review_path, format="turtle")

    g.bind("mall", MALL)
    g.bind("cat", CAT)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("owl", OWL)
    g.bind("xsd", XSD)
    return g


def run_query(g: Graph, sparql_text: str) -> list[dict]:
    """SPARQL 을 실행하고 각 행을 dict 로 정규화한 리스트를 반환합니다.

    리터럴은 Python 값(int, float, str)으로 자연 변환하고, IRI 는 짧은
    QName(예: ``mall:Product``) 으로 줄여 가독성을 높입니다.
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


def print_table(
    rows: list[dict],
    headers: Optional[list[str]] = None,
    max_rows: int = 15,
) -> None:
    """결과 행을 표 형태로 출력합니다.

    pandas 가 있으면 DataFrame 으로, 없으면 단순 컬럼 정렬 출력으로
    fallback 합니다.
    """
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
            print(f"  → 총 {len(df)} 행")
        return

    # pandas 가 없을 경우 단순 출력
    widths = {h: max(len(h), *(len(str(r.get(h, ""))) for r in rows)) for h in headers}
    line = "  " + "  ".join(h.ljust(widths[h]) for h in headers)
    print(line)
    print("  " + "  ".join("-" * widths[h] for h in headers))
    for r in rows[:max_rows]:
        print("  " + "  ".join(str(r.get(h, "")).ljust(widths[h]) for h in headers))
    if len(rows) > max_rows:
        print(f"  ... 외 {len(rows) - max_rows} 행 더 (총 {len(rows)} 행)")
    else:
        print(f"  → 총 {len(rows)} 행")


def pretty_sparql(sparql_text: str) -> None:
    """학습자가 보기 좋게 SPARQL 을 출력합니다 (들여쓰기 보존)."""
    text = textwrap.dedent(sparql_text).strip()
    bar = "  " + "─" * 60
    print(bar)
    for line in text.splitlines():
        print(f"  {line}")
    print(bar)


# --------------------------- 내부 유틸 ---------------------------


def _normalize(g: Graph, value: Any) -> Any:
    """rdflib 값을 Python 친화 표기로 정규화합니다."""
    if value is None:
        return None
    if isinstance(value, rdflib.Literal):
        py = value.toPython()
        # Decimal/날짜는 그대로 두되, 정수/실수/문자열은 그대로
        return py
    if isinstance(value, rdflib.URIRef):
        # 가능하면 prefix 표기로 줄임
        try:
            qname = g.namespace_manager.qname(value)
            return qname
        except Exception:
            return str(value)
    return str(value)


def first(value: Any) -> Any:
    """리스트성 값에서 첫 요소만 안전하게 꺼냅니다."""
    if value is None:
        return None
    if isinstance(value, list):
        return value[0] if value else None
    return value
