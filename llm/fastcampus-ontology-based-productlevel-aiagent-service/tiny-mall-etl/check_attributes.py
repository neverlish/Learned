#!/usr/bin/env python3
"""tiny-mall DB 속성 진단 스크립트 - 상품별 저장된 속성 현황 확인"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "tiny-mall" / "db" / "tiny_mall.db"


def check_attributes():
    if not DB_PATH.exists():
        print(f"DB 파일이 없습니다: {DB_PATH}")
        return

    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    print("\n📊 tiny-mall 상품 속성 조사\n")
    print(f"DB 경로: {DB_PATH}\n")
    print("=" * 60)

    # 모든 상품 조회
    products = con.execute(
        """
        SELECT p.id, p.name, c.name AS category
        FROM products p
        LEFT JOIN product_categories pc ON p.id = pc.product_id
        LEFT JOIN categories c ON pc.category_id = c.id
        ORDER BY p.id
        """
    ).fetchall()

    if not products:
        print("등록된 상품이 없습니다.")
        con.close()
        return

    total_with_attrs = 0
    total_without_attrs = 0

    for product in products:
        pid = product["id"]
        name = product["name"]
        category = product["category"] or "카테고리 없음"

        # 해당 상품의 속성 조회
        attrs = con.execute(
            """
            SELECT attribute_name, attribute_value
            FROM product_attributes
            WHERE product_id = ?
            ORDER BY sort_order
            """,
            (pid,),
        ).fetchall()

        print(f"\n[ID: {pid}] {name}")
        print(f"   카테고리: {category}")

        if attrs:
            total_with_attrs += 1
            print(f"   속성 ({len(attrs)}개):")
            for attr in attrs:
                print(f"     - {attr['attribute_name']}: {attr['attribute_value']}")
        else:
            total_without_attrs += 1
            print("   속성 없음")

    print("\n" + "=" * 60)
    print(f"\n📈 요약:")
    print(f"   전체 상품: {len(products)}개")
    print(f"   속성 있음: {total_with_attrs}개")
    print(f"   속성 없음: {total_without_attrs}개")

    # SQL 직접 확인: 속성 통계
    print("\n📋 SQL 직접 확인 - product_attributes 테이블 통계:")
    stats = con.execute(
        """
        SELECT
            COUNT(DISTINCT product_id) AS products_with_attrs,
            COUNT(*) AS total_attr_rows,
            AVG(cnt) AS avg_attrs_per_product
        FROM (
            SELECT product_id, COUNT(*) AS cnt
            FROM product_attributes
            GROUP BY product_id
        )
        """
    ).fetchone()

    if stats:
        print(f"   속성 보유 상품 수: {stats['products_with_attrs']}개")
        print(f"   전체 속성 행 수:   {stats['total_attr_rows']}개")
        avg = stats["avg_attrs_per_product"]
        print(f"   상품당 평균 속성:  {avg:.1f}개" if avg else "   상품당 평균 속성:  0개")

    con.close()
    print()


if __name__ == "__main__":
    check_attributes()
