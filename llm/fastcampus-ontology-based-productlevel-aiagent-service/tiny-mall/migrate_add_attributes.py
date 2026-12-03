#!/usr/bin/env python3
"""
tiny-mall 데이터베이스 마이그레이션: product_attributes 테이블 추가

이 스크립트는 기존 tiny_mall.db에 product_attributes 테이블을 추가합니다.
제품의 유연한 속성/특성을 key-value 형식으로 저장합니다.

테이블이 이미 존재하면 아무 작업도 수행하지 않습니다.

사용법:
    python migrate_add_attributes.py
"""

import sqlite3
import sys
from pathlib import Path

# DB 경로
PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "db" / "tiny_mall.db"

print(f"📍 데이터베이스 경로: {DB_PATH}")

if not DB_PATH.exists():
    print(f"❌ 데이터베이스 파일을 찾을 수 없습니다: {DB_PATH}")
    sys.exit(1)

try:
    con = sqlite3.connect(DB_PATH)
    cursor = con.cursor()

    # product_attributes 테이블이 이미 존재하는지 확인
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='product_attributes'"
    )
    if cursor.fetchone():
        print("✅ product_attributes 테이블이 이미 존재합니다. 마이그레이션을 건너뜁니다.")
        con.close()
        sys.exit(0)

    print("\n🔧 product_attributes 테이블 생성 중...")

    # product_attributes 테이블 생성 (유연한 key-value 구조)
    cursor.execute(
        """
        CREATE TABLE product_attributes (
            id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            attribute_name VARCHAR(100) NOT NULL,
            attribute_value TEXT NOT NULL,
            sort_order INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
        )
        """
    )

    # 인덱스 생성 (조회 성능 향상)
    cursor.execute(
        "CREATE INDEX idx_product_attributes_product_id ON product_attributes(product_id)"
    )
    cursor.execute(
        "CREATE INDEX idx_product_attributes_name ON product_attributes(product_id, attribute_name)"
    )
    cursor.execute(
        "CREATE INDEX idx_product_attributes_sort ON product_attributes(product_id, sort_order)"
    )

    con.commit()
    print("✅ product_attributes 테이블이 성공적으로 생성되었습니다!")

    # 테이블 정보 확인
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='product_attributes'")
    schema = cursor.fetchone()[0]
    print(f"\n📋 생성된 테이블 스키마:\n{schema}")

    # 인덱스 확인
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='product_attributes'"
    )
    indexes = cursor.fetchall()
    print(f"\n🔍 생성된 인덱스:")
    for idx in indexes:
        print(f"   - {idx[0]}")

    con.close()
    print("\n✨ 마이그레이션 완료!")

except Exception as e:
    print(f"❌ 마이그레이션 실패: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
