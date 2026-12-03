"""
Tiny-Mall 데이터베이스 엔진, 세션 관리, 자동 초기화

이 모듈은 SQLAlchemy를 사용하여 SQLite 데이터베이스에 연결하고
테이블을 관리합니다. 모듈을 import 할 때 자동으로 데이터베이스를 초기화합니다.
"""

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from utils.models import Base

# ============================================================================
# 데이터베이스 경로 설정
# ============================================================================

# 현재 파일의 부모 디렉토리를 프로젝트 루트로 설정
# utils/database.py -> tiny-mall/ (프로젝트 루트)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent

# db/ 디렉토리 경로
DB_DIR = _PROJECT_ROOT / "db"

# SQLite 데이터베이스 파일 경로 (db/tiny_mall.db)
DB_PATH = DB_DIR / "tiny_mall.db"

# SQLAlchemy 연결 문자열
DATABASE_URL = f"sqlite:///{DB_PATH}"

# ============================================================================
# 데이터베이스 디렉토리 생성
# ============================================================================

# db/ 디렉토리가 없으면 자동으로 생성 (부모 디렉토리도 함께 생성)
DB_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================================
# SQLAlchemy 엔진 생성
# ============================================================================

# SQLite 데이터베이스 엔진 생성
# - echo=False: SQL 쿼리를 콘솔에 출력하지 않음
# - check_same_thread=False: Streamlit의 멀티스레드 환경에서도 작동
engine = create_engine(
    DATABASE_URL,
    echo=False,  # SQL 쿼리 로깅 비활성화
    connect_args={"check_same_thread": False},  # SQLite 멀티스레드 지원
)

# ============================================================================
# 세션 팩토리 생성
# ============================================================================

# SessionLocal: 새로운 데이터베이스 세션을 생성하는 함수
# 각 요청이나 작업마다 새로운 세션을 생성하여 사용합니다
SessionLocal = sessionmaker(bind=engine)


# ============================================================================
# 데이터베이스 초기화 함수
# ============================================================================

def init_db():
    """
    모든 테이블을 생성합니다.

    SQLAlchemy 모델에 정의된 모든 테이블이 데이터베이스에 존재하지 않으면 생성합니다.
    이미 존재하는 테이블은 변경되지 않습니다.

    사용 예:
        from utils.database import init_db
        init_db()  # 테이블 생성 또는 확인
    """
    Base.metadata.create_all(bind=engine)


# ============================================================================
# 세션 관리 함수
# ============================================================================

def get_session():
    """
    새로운 데이터베이스 세션을 생성하고 반환합니다.

    반환된 세션은 사용 후 반드시 close()로 닫아야 합니다.
    또는 with 문과 함께 context manager로 사용할 수 있습니다.

    반환값:
        sqlalchemy.orm.Session: 새로운 데이터베이스 세션

    사용 예:
        # 방법 1: 수동으로 close
        session = get_session()
        try:
            products = session.query(Product).all()
        finally:
            session.close()

        # 방법 2: context manager 사용
        from contextlib import contextmanager
        @contextmanager
        def get_session_context():
            session = get_session()
            try:
                yield session
            finally:
                session.close()
    """
    return SessionLocal()


# ============================================================================
# CRUD 헬퍼 함수
# ============================================================================

from utils.models import Product, Category, ProductCategory, Review, SocialLink, ProductAttribute


def get_products(session):
    """모든 상품 목록을 반환합니다."""
    return session.query(Product).order_by(Product.created_at.desc()).all()


def get_product_by_id(session, product_id):
    """ID로 상품을 조회합니다."""
    return session.query(Product).filter(Product.id == product_id).first()


def get_categories(session):
    """모든 카테고리 목록을 반환합니다."""
    return session.query(Category).order_by(Category.name).all()


def get_products_by_category(session, category_id):
    """특정 카테고리에 속하는 상품 목록을 반환합니다."""
    return (
        session.query(Product)
        .join(ProductCategory)
        .filter(ProductCategory.category_id == category_id)
        .all()
    )


def search_products(session, query):
    """상품명으로 검색합니다."""
    return (
        session.query(Product)
        .filter(Product.name.ilike(f"%{query}%"))
        .all()
    )


def get_reviews_by_product(session, product_id):
    """특정 상품의 리뷰 목록을 반환합니다."""
    return (
        session.query(Review)
        .filter(Review.product_id == product_id)
        .order_by(Review.created_at.desc())
        .all()
    )


def get_social_links_by_product(session, product_id):
    """특정 상품의 SNS 링크 목록을 반환합니다."""
    return (
        session.query(SocialLink)
        .filter(SocialLink.product_id == product_id)
        .all()
    )


def add_product(session, name, description, price, image_url=None, category_ids=None):
    """새 상품을 추가합니다."""
    product = Product(
        name=name, description=description, price=price, image_url=image_url
    )
    session.add(product)
    session.flush()
    if category_ids:
        for cid in category_ids:
            session.add(ProductCategory(product_id=product.id, category_id=cid))
    session.commit()
    return product


def update_product(session, product_id, name=None, description=None, price=None, image_url=None):
    """상품 정보를 수정합니다."""
    product = get_product_by_id(session, product_id)
    if not product:
        return None
    if name is not None:
        product.name = name
    if description is not None:
        product.description = description
    if price is not None:
        product.price = price
    if image_url is not None:
        product.image_url = image_url
    session.commit()
    return product


def delete_product(session, product_id):
    """상품을 삭제합니다."""
    product = get_product_by_id(session, product_id)
    if product:
        session.delete(product)
        session.commit()


def add_category(session, name, description=""):
    """새 카테고리를 추가합니다."""
    category = Category(name=name, description=description)
    session.add(category)
    session.commit()
    return category


def delete_category(session, category_id):
    """카테고리를 삭제합니다."""
    category = session.query(Category).filter(Category.id == category_id).first()
    if category:
        session.delete(category)
        session.commit()


def add_review(session, product_id, rating, comment):
    """새 리뷰를 추가합니다."""
    review = Review(product_id=product_id, rating=rating, comment=comment)
    session.add(review)
    session.commit()
    return review


def add_social_link(session, product_id, platform, url):
    """새 SNS 링크를 추가합니다."""
    link = SocialLink(product_id=product_id, platform=platform, url=url)
    session.add(link)
    session.commit()
    return link


def delete_social_link(session, link_id):
    """SNS 링크를 삭제합니다."""
    link = session.query(SocialLink).filter(SocialLink.id == link_id).first()
    if link:
        session.delete(link)
        session.commit()


def get_attributes_by_product(session, product_id):
    """특정 상품의 속성 목록을 반환합니다. (sort_order 순서로 정렬)"""
    return (
        session.query(ProductAttribute)
        .filter(ProductAttribute.product_id == product_id)
        .order_by(ProductAttribute.sort_order, ProductAttribute.id)
        .all()
    )


def add_product_attribute(session, product_id, attribute_name, attribute_value, sort_order=0):
    """상품에 속성을 추가합니다.

    사용 예:
        add_product_attribute(session, product_id=1,
                            attribute_name="화면크기",
                            attribute_value="6.1인치")
    """
    attr = ProductAttribute(
        product_id=product_id,
        attribute_name=attribute_name,
        attribute_value=attribute_value,
        sort_order=sort_order,
    )
    session.add(attr)
    session.commit()
    return attr


def add_product_attributes_batch(session, product_id, attributes_dict):
    """상품에 여러 속성을 일괄 추가합니다. (딕셔너리 형식)

    사용 예:
        attributes = {
            "화면크기": "6.1인치",
            "프로세서": "Apple M3",
            "메모리": "8GB",
            "배터리": "3000mAh",
        }
        add_product_attributes_batch(session, product_id, attributes)
    """
    for order, (attr_name, attr_value) in enumerate(attributes_dict.items()):
        attr = ProductAttribute(
            product_id=product_id,
            attribute_name=attr_name,
            attribute_value=str(attr_value),
            sort_order=order,
        )
        session.add(attr)
    session.commit()


def update_product_attribute(session, attribute_id, attribute_name=None, attribute_value=None, sort_order=None):
    """상품 속성을 수정합니다."""
    attr = session.query(ProductAttribute).filter(ProductAttribute.id == attribute_id).first()
    if not attr:
        return None
    if attribute_name is not None:
        attr.attribute_name = attribute_name
    if attribute_value is not None:
        attr.attribute_value = attribute_value
    if sort_order is not None:
        attr.sort_order = sort_order
    session.commit()
    return attr


def delete_product_attribute(session, attribute_id):
    """상품 속성을 삭제합니다."""
    attr = session.query(ProductAttribute).filter(ProductAttribute.id == attribute_id).first()
    if attr:
        session.delete(attr)
        session.commit()


def delete_all_product_attributes(session, product_id):
    """특정 상품의 모든 속성을 삭제합니다."""
    session.query(ProductAttribute).filter(ProductAttribute.product_id == product_id).delete()
    session.commit()


# ============================================================================
# 모듈 import 시 자동 초기화
# ============================================================================

# 이 모듈을 import 할 때 자동으로 데이터베이스 테이블을 초기화합니다
# 첫 실행 시에만 테이블을 생성하고, 이후에는 아무 작업도 수행하지 않습니다
init_db()
