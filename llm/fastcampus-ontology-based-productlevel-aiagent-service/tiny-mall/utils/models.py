"""
Tiny-Mall SQLAlchemy ORM 모델 정의

이 모듈은 쇼핑몰 애플리케이션의 데이터베이스 테이블을 SQLAlchemy ORM으로 정의합니다.
7개의 테이블로 구성: products, categories, product_categories, reviews, social_links, orders, order_items
"""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """SQLAlchemy 모델의 기본 클래스 - 모든 테이블 모델이 이를 상속받습니다."""
    pass


class Product(Base):
    """
    상품 모델 (products 테이블)

    쇼핑몰의 상품 정보를 저장합니다.
    - id: 상품의 고유 식별자 (자동 증가)
    - name: 상품명 (필수)
    - description: 상품 상세 설명
    - price: 상품 가격 (소수점 2자리)
    - image_url: 상품 이미지 URL
    - created_at: 생성 날짜 (자동 생성)
    - updated_at: 수정 날짜 (자동 갱신)

    관계:
    - categories: 다대다 관계로 여러 카테고리에 속함
    - reviews: 일대다 관계로 여러 리뷰를 가짐
    - social_links: 일대다 관계로 여러 SNS 링크를 가짐
    - order_items: 여러 주문에 포함될 수 있음
    """
    __tablename__ = "products"

    # 기본 필드
    id = Column(Integer, primary_key=True, autoincrement=True)  # 상품 ID
    name = Column(String(255), nullable=False)  # 상품명 (필수)
    description = Column(Text)  # 상품 설명
    price = Column(Numeric(10, 2), nullable=False)  # 가격 (필수, 소수점 2자리)
    image_url = Column(String(255))  # 상품 이미지 URL
    created_at = Column(DateTime, default=datetime.now)  # 생성 날짜
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)  # 수정 날짜

    # 관계설정
    categories = relationship(
        "Category", secondary="product_categories", back_populates="products"
    )  # 상품이 속하는 카테고리 목록
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")  # 상품에 대한 리뷰
    social_links = relationship(
        "SocialLink", back_populates="product", cascade="all, delete-orphan"
    )  # 상품의 SNS 링크
    attributes = relationship(
        "ProductAttribute", back_populates="product", cascade="all, delete-orphan"
    )  # 상품의 유연한 속성들 (key-value 형식)
    order_items = relationship("OrderItem", back_populates="product")  # 이 상품이 포함된 주문 항목들


class Category(Base):
    """
    카테고리 모델 (categories 테이블)

    상품을 분류하는 카테고리 정보를 저장합니다.
    - id: 카테고리의 고유 식별자 (자동 증가)
    - name: 카테고리명 (필수, 중복 불가)
    - description: 카테고리 설명

    관계:
    - products: 다대다 관계로 여러 상품을 포함 가능
    """
    __tablename__ = "categories"

    # 기본 필드
    id = Column(Integer, primary_key=True, autoincrement=True)  # 카테고리 ID
    name = Column(String(100), nullable=False, unique=True)  # 카테고리명 (필수, 중복 불가)
    description = Column(Text)  # 카테고리 설명

    # 관계설정
    products = relationship(
        "Product", secondary="product_categories", back_populates="categories"
    )  # 이 카테고리에 속하는 상품 목록


class ProductCategory(Base):
    """
    상품-카테고리 매핑 모델 (product_categories 테이블)

    상품과 카테고리 간의 다대다 관계를 처리하는 중간 테이블입니다.
    한 상품은 여러 카테고리에 속할 수 있고, 한 카테고리는 여러 상품을 포함할 수 있습니다.
    """
    __tablename__ = "product_categories"

    # 외래키를 복합 기본키로 사용
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )  # 상품 ID (참조: products.id)
    category_id = Column(
        Integer, ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True
    )  # 카테고리 ID (참조: categories.id)


class Review(Base):
    """
    리뷰 모델 (reviews 테이블)

    상품에 대한 고객 리뷰와 별점을 저장합니다.
    - id: 리뷰의 고유 식별자 (자동 증가)
    - product_id: 해당 상품의 ID (필수)
    - rating: 별점 1~5 (필수, 범위 제약)
    - comment: 리뷰 내용
    - created_at: 작성 날짜
    - updated_at: 수정 날짜

    관계:
    - product: 해당 상품 정보
    """
    __tablename__ = "reviews"

    # 기본 필드
    id = Column(Integer, primary_key=True, autoincrement=True)  # 리뷰 ID
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )  # 상품 ID (필수, 참조: products.id)
    rating = Column(Integer, nullable=False)  # 별점 1~5 (필수)
    comment = Column(Text)  # 리뷰 내용
    created_at = Column(DateTime, default=datetime.now)  # 작성 날짜
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)  # 수정 날짜

    # 관계설정
    product = relationship("Product", back_populates="reviews")  # 이 리뷰의 대상 상품

    # 데이터 검증: 별점은 반드시 1~5 사이여야 함
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="check_rating_range"),
    )


class SocialLink(Base):
    """
    SNS 링크 모델 (social_links 테이블)

    상품과 연결된 SNS 계정/채널 정보를 저장합니다.
    - id: 링크의 고유 식별자 (자동 증가)
    - product_id: 해당 상품의 ID (필수)
    - platform: SNS 플랫폼명 (instagram, tiktok, youtube 등)
    - url: SNS 프로필/채널 URL
    - created_at: 생성 날짜
    - updated_at: 수정 날짜

    관계:
    - product: 해당 상품 정보
    """
    __tablename__ = "social_links"

    # 기본 필드
    id = Column(Integer, primary_key=True, autoincrement=True)  # SNS 링크 ID
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )  # 상품 ID (필수, 참조: products.id)
    platform = Column(String(50), nullable=False)  # SNS 플랫폼명 (필수)
    url = Column(String(500), nullable=False)  # SNS URL (필수)
    created_at = Column(DateTime, default=datetime.now)  # 생성 날짜
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)  # 수정 날짜

    # 관계설정
    product = relationship("Product", back_populates="social_links")  # 이 SNS 링크의 대상 상품


class Order(Base):
    """
    주문 모델 (orders 테이블)

    고객의 주문 정보를 저장합니다.
    - id: 주문의 고유 식별자 (자동 증가)
    - order_date: 주문 날짜
    - total_price: 총 주문 금액
    - status: 주문 상태 (pending, completed, cancelled)
    - created_at: 생성 날짜
    - updated_at: 수정 날짜

    관계:
    - items: 이 주문에 포함된 주문 항목들
    """
    __tablename__ = "orders"

    # 기본 필드
    id = Column(Integer, primary_key=True, autoincrement=True)  # 주문 ID
    order_date = Column(DateTime, nullable=False, default=datetime.now)  # 주문 날짜 (필수)
    total_price = Column(Numeric(10, 2), nullable=False)  # 총 금액 (필수)
    status = Column(String(20), nullable=False, default="pending")  # 주문 상태 (기본값: pending)
    created_at = Column(DateTime, default=datetime.now)  # 생성 날짜
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)  # 수정 날짜

    # 관계설정
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")  # 이 주문의 항목들


class OrderItem(Base):
    """
    주문 항목 모델 (order_items 테이블)

    주문에 포함된 개별 상품 정보를 저장합니다.
    한 주문은 여러 상품을 포함할 수 있으므로 이를 표현하기 위한 테이블입니다.
    - id: 항목의 고유 식별자 (자동 증가)
    - order_id: 해당 주문의 ID (필수)
    - product_id: 해당 상품의 ID (필수)
    - quantity: 상품 수량
    - price: 주문 당시의 상품 가격 (나중에 가격 변동시 추적하기 위해 저장)
    - created_at: 생성 날짜

    관계:
    - order: 해당 주문 정보
    - product: 해당 상품 정보
    """
    __tablename__ = "order_items"

    # 기본 필드
    id = Column(Integer, primary_key=True, autoincrement=True)  # 항목 ID
    order_id = Column(
        Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )  # 주문 ID (필수, 참조: orders.id)
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )  # 상품 ID (필수, 참조: products.id)
    quantity = Column(Integer, nullable=False)  # 상품 수량 (필수)
    price = Column(Numeric(10, 2), nullable=False)  # 주문 당시 가격 (필수)
    created_at = Column(DateTime, default=datetime.now)  # 생성 날짜

    # 관계설정
    order = relationship("Order", back_populates="items")  # 이 항목이 포함된 주문
    product = relationship("Product", back_populates="order_items")  # 이 항목의 상품


class ProductAttribute(Base):
    """
    상품 속성 모델 (product_attributes 테이블)

    상품의 유연한 속성/특성을 key-value 형식으로 저장합니다.
    모든 종류의 속성을 저장할 수 있습니다 (화면크기, 프로세서, 메모리, 사이즈, 소재 등).
    한 상품은 여러 속성을 가질 수 있습니다.

    예시:
    - product_id: 1, attribute_name: "화면크기", attribute_value: "6.1인치"
    - product_id: 1, attribute_name: "프로세서", attribute_value: "Apple M3"
    - product_id: 2, attribute_name: "사이즈", attribute_value: "M"
    - product_id: 2, attribute_name: "소재", attribute_value: "100% 면"

    필드:
    - id: 속성의 고유 식별자 (자동 증가)
    - product_id: 해당 상품의 ID (필수, FK)
    - attribute_name: 속성 이름 (예: 화면크기, 프로세서, 메모리, 색상, 무게 등)
    - attribute_value: 속성 값 (예: 6.1인치, Apple M3, 8GB, 검정색, 550g 등)
    - sort_order: 표시 순서 (작은 수가 먼저 표시됨)
    - created_at: 생성 날짜
    - updated_at: 수정 날짜

    관계:
    - product: 해당 상품 정보
    """
    __tablename__ = "product_attributes"

    # 기본 필드
    id = Column(Integer, primary_key=True, autoincrement=True)  # 속성 ID
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )  # 상품 ID (필수, FK → products.id)
    attribute_name = Column(String(100), nullable=False)  # 속성 이름 (예: 화면크기, 프로세서, 색상)
    attribute_value = Column(Text, nullable=False)  # 속성 값 (예: 6.1인치, Apple M3, 빨강)
    sort_order = Column(Integer, default=0)  # 표시 순서 (기본값: 0)
    created_at = Column(DateTime, default=datetime.now)  # 생성 날짜
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)  # 수정 날짜

    # 관계설정
    product = relationship("Product", back_populates="attributes")  # 이 속성이 속한 상품
