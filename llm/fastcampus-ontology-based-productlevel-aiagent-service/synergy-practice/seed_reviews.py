#!/usr/bin/env python3
"""SQLite ``reviews`` 테이블 시드 스크립트.

이 스크립트는 다음 작업을 합니다.

1. ``data/tiny_mall.db`` 의 ``reviews`` 테이블이 비어 있는지 확인
2. ``../sparql-practice/data/review.ttl`` 을 rdflib SPARQL 로 파싱
3. 90 행을 INSERT 후 commit, 결과 카운트 출력

idempotent: 이미 시드된 DB 에서는 재실행해도 안전합니다.

사용법::

    .venv/bin/python seed_reviews.py
"""

from __future__ import annotations

import os
import sqlite3
import sys
from datetime import datetime, timezone

import rdflib
from rdflib import Graph, Namespace
from rdflib.namespace import XSD


DB_PATH = os.path.join("data", "tiny_mall.db")
REVIEW_TTL = os.path.join(
    "..", "sparql-practice", "data", "review.ttl"
)

MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
MALL = Namespace(MALL_IRI)


SPARQL_EXTRACT = """
PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

SELECT ?rid ?pid ?rating ?comment WHERE {
  ?p mall:hasReview ?r .
  ?r a mall:Review ;
     mall:hasRating ?rating ;
     mall:hasComment ?comment .
  BIND(STRAFTER(STR(?r), "review/") AS ?rid)
  BIND(STRAFTER(STR(?p), "product/") AS ?pid)
}
ORDER BY xsd:integer(?rid)
"""


def banner(title: str) -> None:
    bar = "=" * 72
    print(f"\n{bar}\n  {title}\n{bar}")


def ensure_db_exists(path: str) -> None:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"DB 파일을 찾을 수 없습니다: {path}\n"
            f"`tiny-mall/db/tiny_mall.db` 를 `data/` 로 복사하세요."
        )


def ensure_ttl_exists(path: str) -> None:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"리뷰 TTL 파일을 찾을 수 없습니다: {path}\n"
            f"`sparql-practice/data/review.ttl` 가 필요합니다."
        )


def count_reviews(conn: sqlite3.Connection) -> int:
    cur = conn.execute("SELECT COUNT(*) FROM reviews")
    return int(cur.fetchone()[0])


def parse_review_ttl(path: str) -> list[tuple[int, int, int, str]]:
    """review.ttl 에서 (rid, pid, rating, comment) 튜플 리스트를 추출합니다."""
    g = Graph()
    g.parse(path, format="turtle")
    g.bind("mall", MALL)

    rows: list[tuple[int, int, int, str]] = []
    for r in g.query(SPARQL_EXTRACT):
        rid = int(str(r["rid"]))
        pid = int(str(r["pid"]))
        rating = int(r["rating"].toPython()) if isinstance(r["rating"], rdflib.Literal) else int(r["rating"])
        comment = str(r["comment"])
        rows.append((rid, pid, rating, comment))
    return rows


def insert_reviews(conn: sqlite3.Connection, rows: list[tuple[int, int, int, str]]) -> int:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    payload = [(rid, pid, rating, comment, now, now) for rid, pid, rating, comment in rows]
    conn.executemany(
        """
        INSERT INTO reviews (id, product_id, rating, comment, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        payload,
    )
    conn.commit()
    return len(payload)


def main() -> None:
    banner("SQLite reviews 테이블 시드 (synergy-practice)")
    ensure_db_exists(DB_PATH)
    ensure_ttl_exists(REVIEW_TTL)

    conn = sqlite3.connect(DB_PATH)
    try:
        existing = count_reviews(conn)
        if existing > 0:
            print(f"  - 이미 {existing} 행이 존재합니다 --- 시드 건너뜁니다 (idempotent).")
            print("  - 재시드가 필요하면 먼저 reviews 테이블을 비우세요:")
            print('      sqlite3 data/tiny_mall.db "DELETE FROM reviews;"')
            return

        print(f"  - DB 경로       : {DB_PATH}")
        print(f"  - 리뷰 TTL      : {REVIEW_TTL}")

        rows = parse_review_ttl(REVIEW_TTL)
        print(f"  - TTL 추출 행수 : {len(rows)}")

        n_inserted = insert_reviews(conn, rows)
        n_after = count_reviews(conn)
        print(f"  - INSERT 행수   : {n_inserted}")
        print(f"  - 시드 후 행수  : {n_after}")
        print("  ✓ 시드 완료 --- 다음 단계: synergy_practice.py 실행")
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        print(f"✗ {e}", file=sys.stderr)
        sys.exit(1)
