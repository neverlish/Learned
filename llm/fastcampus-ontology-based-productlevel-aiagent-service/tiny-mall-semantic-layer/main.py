#!/usr/bin/env python3
"""
Tiny Mall Semantic Layer - 메인 실행 스크립트
==============================================

이 스크립트는 Semantic Layer를 다양한 방식으로 사용하는 예제를 보여줍니다.

실행: python main.py
"""

from semantic_layer import SemanticLayer
import sys
from pathlib import Path


def print_header(title: str, level: int = 1):
    """
    제목을 형식에 맞춰 출력합니다

    Args:
        title (str): 출력할 제목
        level (int): 제목 레벨 (1: 최상위, 숫자가 클수록 부제목)
    """
    if level == 1:
        # 최상위 제목
        print("\n" + "=" * 80)
        print(title)
        print("=" * 80)
    elif level == 2:
        # 중제목
        print("\n" + title)
        print("-" * 80)
    else:
        # 소제목
        print(f"\n>>> {title}")


def example_1_schema_overview(sl: SemanticLayer):
    """
    예제 1: 스키마 개요 및 매핑 규칙 확인

    데이터베이스의 스키마와 정의된 의미 매핑 규칙을 표시합니다.
    """
    print_header("예제 1: 스키마 개요 및 매핑 규칙", level=2)

    # 스키마 정보 가져오기
    schema_info = sl.get_schema_info()

    # 클래스 매핑 표시
    print("\n[1] 클래스 매핑 (테이블 -> 개체 유형)")
    print("-" * 80)
    for table_name, class_info in schema_info["classes"].items():
        print(f"테이블: {table_name:25} -> 개체: {class_info['name']:15} | {class_info['description']}")

    # 관계 매핑 표시
    print("\n[2] 관계 매핑 (외래키/연결 테이블 -> 관계)")
    print("-" * 80)
    for rel_name, rel_info in schema_info["relations"].items():
        print(f"관계명: {rel_name:25} | {rel_info['description']}")

    # 규칙 매핑 표시
    print("\n[3] 의미 규칙 (제약 조건)")
    print("-" * 80)
    for rule_name, rule_info in schema_info["rules"].items():
        severity = rule_info["severity"] if "severity" in rule_info else "warning"
        print(f"규칙: {rule_name:20} | {rule_info['description']:30} | 심각도: {severity}")


def example_2_single_product(sl: SemanticLayer):
    """
    예제 2: 단일 상품 기본 정보 추출

    특정 ID의 상품 기본 정보를 추출하고 JSON으로 표현합니다.
    """
    print_header("예제 2: 단일 상품 기본 정보 추출", level=2)

    # 추출할 상품 ID
    product_id = 1

    print(f"\n상품 ID {product_id}의 기본 정보를 추출합니다...")

    # 상품 추출
    product = sl.extract_product(product_id)

    if product:
        print(f"\n추출 결과:")
        print(sl.represent_as_json(product))

        # 추출된 필드 설명
        print("\n[추출된 필드 설명]")
        print(f"  - type: 개체 유형 = {product['type']}")
        print(f"  - id: 상품 ID = {product['id']}")
        print(f"  - hasName: 상품명 = {product['hasName']}")
        print(f"  - hasPrice: 가격 = {product['hasPrice']['value']:,} {product['hasPrice']['currency']}")
        if product['hasDescription']:
            print(f"  - hasDescription: 설명 = {product['hasDescription'][:50]}...")
        print(f"  - hasImage: 이미지 URL = {product['hasImage']}")
    else:
        print(f"상품 ID {product_id}를 찾을 수 없습니다")


def example_3_product_with_relations(sl: SemanticLayer):
    """
    예제 3: 관계를 포함한 완전한 상품 정보 추출

    상품의 모든 관련 데이터(카테고리, 속성, 리뷰, 소셜링크)를 포함하여 추출합니다.
    """
    print_header("예제 3: 관계를 포함한 완전한 상품 정보 추출", level=2)

    product_id = 1

    print(f"\n상품 ID {product_id}의 완전한 정보를 추출합니다...")
    print("(카테고리, 속성, 리뷰, 소셜 링크 포함)")

    # 완전한 상품 정보 추출
    product = sl.extract_product_with_relations(product_id)

    if product:
        print(f"\n추출 결과 (JSON 형식):")
        print(sl.represent_as_json(product))

        # 추출된 관계 정보 요약
        print("\n[추출된 관계 정보 요약]")

        if "belongsToCategory" in product and product["belongsToCategory"]:
            print(f"\n카테고리 (belongsToCategory): {len(product['belongsToCategory'])}개")
            for category in product["belongsToCategory"]:
                print(f"  - {category['hasName']}")

        if "hasAttribute" in product and product["hasAttribute"]:
            print(f"\n속성 (hasAttribute): {len(product['hasAttribute'])}개")
            for attr in product["hasAttribute"]:
                print(f"  - {attr['propertyType']}: {attr['propertyValue']}")

        if "hasReview" in product and product["hasReview"]:
            print(f"\n리뷰 (hasReview): {len(product['hasReview'])}개")
            for review in product["hasReview"]:
                rating_star = "★" * review["hasRating"] + "☆" * (5 - review["hasRating"])
                comment = review["hasComment"][:50] + "..." if review["hasComment"] else "코멘트 없음"
                print(f"  - [{rating_star}] {comment}")

        if "hasSocialLink" in product and product["hasSocialLink"]:
            print(f"\n소셜 링크 (hasSocialLink): {len(product['hasSocialLink'])}개")
            for link in product["hasSocialLink"]:
                print(f"  - {link['platform']}: {link['url']}")
    else:
        print(f"상품 ID {product_id}를 찾을 수 없습니다")


def example_4_validation(sl: SemanticLayer):
    """
    예제 4: 추출된 데이터 검증

    추출된 의미 데이터가 정의된 규칙을 만족하는지 검증합니다.
    """
    print_header("예제 4: 추출된 데이터 검증", level=2)

    product_id = 1

    print(f"\n상품 ID {product_id}의 데이터를 검증합니다...")

    # 상품 정보 추출 및 검증
    product = sl.extract_product_with_relations(product_id)

    if product:
        # 검증 수행
        is_valid = sl.validate_semantic_data(product)

        if is_valid:
            print("\n검증 결과: 통과 (모든 규칙을 만족합니다)")
            print("\n만족된 규칙:")
            print("  - type 필드 존재: 개체 유형이 명시됨")
            print("  - hasName 필드 존재 및 유효: 상품명이 필수 필드")
            print("  - hasPrice 필드 유효: 가격이 양수")
            print("  - 리뷰 평점 유효: 모든 평점이 1~5 범위")
        else:
            print("\n검증 결과: 실패 (규칙을 위반합니다)")
    else:
        print(f"상품 ID {product_id}를 찾을 수 없습니다")


def example_5_all_products(sl: SemanticLayer):
    """
    예제 5: 모든 상품 목록 조회

    데이터베이스의 모든 상품을 추출하고 통계를 제공합니다.
    """
    print_header("예제 5: 모든 상품 목록 조회", level=2)

    print("\n모든 상품을 추출 중...")

    # 모든 상품 추출 (관계 제외)
    all_products = sl.extract_all_products(with_relations=False)

    print(f"\n총 {len(all_products)}개의 상품을 찾았습니다")

    if all_products:
        print("\n[상품 목록]")
        print("-" * 80)
        for i, product in enumerate(all_products, 1):
            price = product["hasPrice"]["value"]
            print(f"{i}. {product['hasName']:30} | ID: {product['id']:3} | 가격: {price:>10,} KRW")

        # 통계
        print("\n[통계]")
        print("-" * 80)
        prices = [p["hasPrice"]["value"] for p in all_products]
        avg_price = sum(prices) / len(prices) if prices else 0
        min_price = min(prices) if prices else 0
        max_price = max(prices) if prices else 0

        print(f"평균 가격: {avg_price:,.0f} KRW")
        print(f"최저 가격: {min_price:,.0f} KRW")
        print(f"최고 가격: {max_price:,.0f} KRW")


def example_6_category_statistics(sl: SemanticLayer):
    """
    예제 6: 카테고리별 통계

    각 카테고리의 상품 개수, 평균 가격 등의 통계를 추출합니다.
    """
    print_header("예제 6: 카테고리별 통계", level=2)

    print("\n카테고리별 통계를 계산 중...")

    # 통계 추출
    stats = sl.extract_category_statistics()

    print(f"\n추출 결과 (JSON 형식):")
    print(sl.represent_as_json(stats))

    # 통계 요약
    print("\n[카테고리별 통계 요약]")
    print("-" * 80)
    print(f"{'카테고리':30} | {'상품수':>6} | {'평균가격':>12} | {'최저가':>12} | {'최고가':>12}")
    print("-" * 80)

    for stat in stats["categoryStatistics"]:
        category_name = stat["category"]["hasName"]
        product_count = stat["productCount"]
        avg_price = stat["averagePrice"]["value"]
        min_price = stat["minimumPrice"]["value"]
        max_price = stat["maximumPrice"]["value"]

        print(f"{category_name:30} | {product_count:>6} | {avg_price:>10,.0f} | {min_price:>10,.0f} | {max_price:>10,.0f}")


def example_7_category_with_products(sl: SemanticLayer):
    """
    예제 7: 카테고리와 포함된 상품 추출

    특정 카테고리에 속한 모든 상품을 포함하여 카테고리를 추출합니다.
    """
    print_header("예제 7: 카테고리와 포함된 상품 추출", level=2)

    category_id = 1

    print(f"\n카테고리 ID {category_id}의 상품 목록을 추출 중...")

    # 카테고리와 상품 추출
    category = sl.extract_category_with_products(category_id)

    if category:
        print(f"\n추출 결과:")
        print(sl.represent_as_json(category))

        # 요약 정보
        print("\n[카테고리 요약]")
        print("-" * 80)
        print(f"카테고리명: {category['hasName']}")
        if category["hasDescription"]:
            print(f"설명: {category['hasDescription']}")

        if "hasProduct" in category:
            print(f"\n포함된 상품: {len(category['hasProduct'])}개")
            for product in category["hasProduct"]:
                price = product["hasPrice"]["value"]
                print(f"  - {product['hasName']:30} | 가격: {price:>10,} KRW")
    else:
        print(f"카테고리 ID {category_id}를 찾을 수 없습니다")


def example_8_order_with_items(sl: SemanticLayer):
    """
    예제 8: 주문과 주문항목 추출

    특정 주문의 상세 정보와 포함된 모든 상품을 추출합니다.
    """
    print_header("예제 8: 주문과 주문항목 추출", level=2)

    order_id = 1

    print(f"\n주문 ID {order_id}의 상세 정보를 추출 중...")

    # 주문과 항목 추출
    order = sl.extract_order_with_items(order_id)

    if order:
        print(f"\n추출 결과:")
        print(sl.represent_as_json(order))

        # 요약 정보
        print("\n[주문 요약]")
        print("-" * 80)
        print(f"주문 ID: {order['id']}")
        print(f"주문일: {order['orderDate']}")
        print(f"상태: {order['hasStatus']}")
        print(f"총액: {order['hasTotalPrice']['value']:,} {order['hasTotalPrice']['currency']}")

        if "containsOrderItem" in order:
            print(f"\n포함된 상품: {len(order['containsOrderItem'])}개")
            for item in order["containsOrderItem"]:
                product_name = item["containsProduct"]["hasName"]
                quantity = item["quantity"]
                price = item["price"]["value"]
                print(f"  - {product_name:30} x {quantity} = {price:>10,} KRW")
    else:
        print(f"주문 ID {order_id}를 찾을 수 없습니다")


def show_menu():
    """메뉴를 표시합니다"""
    print("\n" + "=" * 80)
    print("Tiny Mall Semantic Layer - 예제 메뉴")
    print("=" * 80)
    print("""
선택 가능한 예제:
  1. 스키마 개요 및 매핑 규칙
  2. 단일 상품 기본 정보 추출
  3. 관계를 포함한 완전한 상품 정보
  4. 추출된 데이터 검증
  5. 모든 상품 목록 조회
  6. 카테고리별 통계
  7. 카테고리와 포함된 상품
  8. 주문과 주문항목 추출
  0. 모든 예제 실행
  q. 종료

선택: """)


def main():
    """
    메인 함수

    사용자 입력을 받아 해당하는 예제를 실행합니다.

    DB 경로 설정 순서:
    1. 명령행 인자: python main.py /path/to/db.db
    2. 환경 변수: TINY_MALL_DB=/path/to/db.db python main.py
    3. 상대 경로: ../tiny-mall/db/tiny_mall.db
    4. 기본 경로: ./tiny_mall.db
    """
    import os

    # DB 경로 결정 (우선순위 순서)
    db_path = None

    # 1. 명령행 인자 확인
    if len(sys.argv) > 1:
        db_path = sys.argv[1]

    # 2. 환경 변수 확인
    elif os.getenv("TINY_MALL_DB"):
        db_path = os.getenv("TINY_MALL_DB")

    # 3. 상대 경로 확인 (프로젝트 루트에서 상대 위치)
    elif Path("../tiny-mall/db/tiny_mall.db").exists():
        db_path = str(Path("../tiny-mall/db/tiny_mall.db").resolve())

    # 4. 현재 디렉토리 확인
    elif Path("./tiny_mall.db").exists():
        db_path = "./tiny_mall.db"

    # DB 파일 존재 확인
    if not db_path or not Path(db_path).exists():
        print("오류: 데이터베이스 파일을 찾을 수 없습니다")
        print("\nDB 경로 설정 방법:")
        print("  1. 명령행: python main.py /path/to/tiny_mall.db")
        print("  2. 환경변수: export TINY_MALL_DB=/path/to/tiny_mall.db")
        print("  3. 상대경로: ../tiny-mall/db/tiny_mall.db 위치에 DB 파일 배치")
        print("  4. 현재디렉토리: ./tiny_mall.db")
        sys.exit(1)

    # Semantic Layer 초기화
    try:
        with SemanticLayer(db_path) as sl:
            print("=" * 80)
            print("Tiny Mall Semantic Layer")
            print("=" * 80)
            print(f"DB 경로: {db_path}")
            print()

            while True:
                show_menu()

                try:
                    choice = input().strip().lower()

                    if choice == "q":
                        print("\n프로그램을 종료합니다.")
                        break
                    elif choice == "0":
                        # 모든 예제 실행
                        example_1_schema_overview(sl)
                        example_2_single_product(sl)
                        example_3_product_with_relations(sl)
                        example_4_validation(sl)
                        example_5_all_products(sl)
                        example_6_category_statistics(sl)
                        example_7_category_with_products(sl)
                        example_8_order_with_items(sl)
                    elif choice == "1":
                        example_1_schema_overview(sl)
                    elif choice == "2":
                        example_2_single_product(sl)
                    elif choice == "3":
                        example_3_product_with_relations(sl)
                    elif choice == "4":
                        example_4_validation(sl)
                    elif choice == "5":
                        example_5_all_products(sl)
                    elif choice == "6":
                        example_6_category_statistics(sl)
                    elif choice == "7":
                        example_7_category_with_products(sl)
                    elif choice == "8":
                        example_8_order_with_items(sl)
                    else:
                        print("잘못된 입력입니다. 다시 선택해주세요.")
                        continue

                except KeyboardInterrupt:
                    print("\n\n프로그램을 종료합니다.")
                    break

    except FileNotFoundError as e:
        print(f"오류: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"오류 발생: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
