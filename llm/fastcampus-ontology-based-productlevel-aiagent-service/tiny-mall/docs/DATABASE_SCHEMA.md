# 작은 쇼핑몰 (Tiny-Mall) - 데이터베이스 스키마

## 📋 개요

학습용 쇼핑몰 데모 애플리케이션의 SQLite 데이터베이스 스키마입니다.
핵심 기능: 제품 카탈로그, 별점/리뷰, SNS 연동, 주문 관리

---

## 🗄️ 데이터베이스 다이어그램

```
┌─────────────────┐
│   categories    │
├─────────────────┤
│ id (PK)         │
│ name            │
│ description     │
└────────┬────────┘
         │
         │ (다대다 관계)
         │
┌────────▼────────────────┐
│  product_categories     │
├─────────────────────────┤
│ product_id (FK)         │
│ category_id (FK)        │
└────────▲────────────────┘
         │
         │
    ┌────┴──────────────────────┬──────────────────┬──────────────┬─────────────────┐
    │                           │                  │              │                 │
┌───┴──────────────┐  ┌────────┴──────┐  ┌────────┴──────┐   ┌──┴────────────┐   ┌┴────────────────┐
│     products     │  │    reviews    │  │ social_links  │   │    orders     │   │  attributes     │
├──────────────────┤  ├───────────────┤  ├───────────────┤   ├───────────────┤   ├─────────────────┤
│ id (PK)          │  │ id (PK)       │  │ id (PK)       │   │ id (PK)       │   │ id (PK)         │
│ name             │  │ product_id(FK)│  │ product_id(FK)│   │ order_date    │   │ product_id(FK)  │
│ description      │  │ rating (1-5)  │  │ platform      │   │ total_price   │   │ attribute_name  │
│ price            │  │ comment       │  │ url           │   │ status        │   │ attribute_value │
│ image_url        │  │ created_at    │  │ created_at    │   │ created_at    │   │ sort_order      │
│ created_at       │  │ updated_at    │  │ updated_at    │   │ updated_at    │   │ created_at      │
│ updated_at       │  └───────────────┘  └───────────────┘   └───┬───────────┘   │ updated_at      │
└──────────┬───────┘                                              │               └─────────────────┘
           │                                                      │
           │ (일대다 관계)                                         │
           │                                                      │
        ┌──┴──────────────┐                                       │
        │                 │                                       │
┌───────┴──────────────────▼────┐                     ┌──────────┴────┐
│       order_items             │                     │ (생략됨)     │
├───────────────────────────────┤                     └──────────────┘
│ id (PK)                       │
│ order_id (FK)                 │
│ product_id (FK)               │
│ quantity                      │
│ price (주문 당시 가격)        │
│ created_at                    │
└───────────────────────────────┘
```

---

## 📑 테이블 상세 정의

### 1️⃣ **products** (상품)

상품의 기본 정보를 저장하는 메인 테이블

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 상품 고유 ID |
| `name` | VARCHAR(255) | NOT NULL | 상품명 |
| `description` | TEXT | | 상품 상세 설명 |
| `price` | DECIMAL(10, 2) | NOT NULL | 상품 가격 |
| `image_url` | VARCHAR(255) | | 상품 이미지 URL |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 생성 날짜 |
| `updated_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 수정 날짜 |

**예시 데이터:**
```
id=1, name="무선 이어폰", price=45000, image_url="/assets/earbuds.jpg"
id=2, name="USB-C 케이블", price=8900, image_url="/assets/cable.jpg"
```

---

### 2️⃣ **categories** (카테고리)

상품을 분류하는 카테고리

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 카테고리 고유 ID |
| `name` | VARCHAR(100) | NOT NULL, UNIQUE | 카테고리명 |
| `description` | TEXT | | 카테고리 설명 |

**예시 데이터:**
```
id=1, name="전자기기", description="휴대폰 액세서리 및 전자기기"
id=2, name="의류", description="옷, 신발 등"
```

---

### 3️⃣ **product_categories** (상품-카테고리 매핑)

상품과 카테고리의 **다대다 관계** 처리

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `product_id` | INTEGER | PRIMARY KEY, FOREIGN KEY | products.id 참조 |
| `category_id` | INTEGER | PRIMARY KEY, FOREIGN KEY | categories.id 참조 |

**예시 데이터:**
```
product_id=1, category_id=1  (무선 이어폰 → 전자기기)
product_id=2, category_id=1  (USB-C 케이블 → 전자기기)
```

**중요:** 한 상품이 여러 카테고리에 속할 수 있음

---

### 4️⃣ **product_attributes** (상품 속성 - key-value 형식)

상품의 유연한 속성/특성을 key-value 형식으로 저장합니다.
모든 종류의 상품(전자제품, 의류, 도서 등)의 다양한 속성을 하나의 테이블로 관리합니다.

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 속성 고유 ID |
| `product_id` | INTEGER | NOT NULL, FOREIGN KEY | products.id 참조 |
| `attribute_name` | VARCHAR(100) | NOT NULL | 속성명 (화면크기, 색상, 사이즈, 저자 등) |
| `attribute_value` | TEXT | NOT NULL | 속성값 (6.1인치, 검정색, M, 홍길동 등) |
| `sort_order` | INTEGER | DEFAULT 0 | 표시 순서 |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 생성 날짜 |
| `updated_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 수정 날짜 |

**예시 데이터:**

전자제품 (iPhone 15):
```
id=1, product_id=1, attribute_name="화면크기", attribute_value="6.1인치", sort_order=0
id=2, product_id=1, attribute_name="프로세서", attribute_value="Apple A17 Pro", sort_order=1
id=3, product_id=1, attribute_name="메모리", attribute_value="6GB", sort_order=2
id=4, product_id=1, attribute_name="배터리", attribute_value="3349mAh", sort_order=3
```

의류 (청바지):
```
id=5, product_id=2, attribute_name="사이즈", attribute_value="32", sort_order=0
id=6, product_id=2, attribute_name="색상", attribute_value="다크 블루", sort_order=1
id=7, product_id=2, attribute_name="소재", attribute_value="100% 면", sort_order=2
id=8, product_id=2, attribute_name="무게", attribute_value="550g", sort_order=3
```

도서 (파이썬 가이드):
```
id=9, product_id=3, attribute_name="저자", attribute_value="한 교수", sort_order=0
id=10, product_id=3, attribute_name="출판사", attribute_value="Tech Press", sort_order=1
id=11, product_id=3, attribute_name="페이지", attribute_value="512쪽", sort_order=2
id=12, product_id=3, attribute_name="발행일", attribute_value="2024-01-15", sort_order=3
```

**특징:**
- 유연한 key-value 구조로 모든 종류의 속성 저장 가능
- 각 상품마다 서로 다른 속성을 가질 수 있음
- `sort_order`로 속성 표시 순서 제어
- 정규화된 설계로 확장성과 유지보수성 우수

**관계:** 한 상품은 여러 속성을 가질 수 있음

**인덱스:**
- `idx_product_attributes_product_id`: product_id로 빠른 조회
- `idx_product_attributes_name`: attribute_name으로 검색
- `idx_product_attributes_sort`: sort_order로 순서 정렬

---

### 6️⃣ **reviews** (리뷰/별점)

상품에 대한 고객 리뷰 및 별점

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 리뷰 고유 ID |
| `product_id` | INTEGER | NOT NULL, FOREIGN KEY | products.id 참조 |
| `rating` | INTEGER | NOT NULL, CHECK(1-5) | 별점 (1~5) |
| `comment` | TEXT | | 리뷰 내용 |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 작성 날짜 |
| `updated_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 수정 날짜 |

**예시 데이터:**
```
id=1, product_id=1, rating=5, comment="정말 좋아요! 음질이 훌륭합니다."
id=2, product_id=1, rating=4, comment="배터리가 오래가요. 추천합니다."
```

**관계:** 한 상품은 여러 개의 리뷰를 가질 수 있음

---

### 7️⃣ **social_links** (SNS 연동)

상품과 연결된 SNS 계정/채널 정보

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 링크 고유 ID |
| `product_id` | INTEGER | NOT NULL, FOREIGN KEY | products.id 참조 |
| `platform` | VARCHAR(50) | NOT NULL | SNS 플랫폼 (instagram, tiktok, youtube, etc.) |
| `url` | VARCHAR(500) | NOT NULL | SNS 프로필/채널 URL |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 생성 날짜 |
| `updated_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 수정 날짜 |

**예시 데이터:**
```
id=1, product_id=1, platform="instagram", url="https://instagram.com/airpods_unboxing"
id=2, product_id=1, platform="tiktok", url="https://tiktok.com/@earbuds_review"
```

**관계:** 한 상품은 여러 SNS 채널을 가질 수 있음

---

### 8️⃣ **orders** (주문)

고객 주문 정보

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 주문 고유 ID |
| `order_date` | TIMESTAMP | NOT NULL, DEFAULT CURRENT_TIMESTAMP | 주문 날짜 |
| `total_price` | DECIMAL(10, 2) | NOT NULL | 총 주문 금액 |
| `status` | VARCHAR(20) | NOT NULL, DEFAULT 'pending' | 주문 상태 (pending, completed, cancelled) |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 생성 날짜 |
| `updated_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 수정 날짜 |

**예시 데이터:**
```
id=1, order_date='2024-03-20', total_price=45000, status='completed'
id=2, order_date='2024-03-21', total_price=53900, status='pending'
```

---

### 9️⃣ **order_items** (주문 항목)

주문에 포함된 상품 목록

| 컬럼명 | 타입 | 제약 | 설명 |
|--------|------|------|------|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | 항목 고유 ID |
| `order_id` | INTEGER | NOT NULL, FOREIGN KEY | orders.id 참조 |
| `product_id` | INTEGER | NOT NULL, FOREIGN KEY | products.id 참조 |
| `quantity` | INTEGER | NOT NULL | 수량 |
| `price` | DECIMAL(10, 2) | NOT NULL | 주문 당시 상품 가격 |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 생성 날짜 |

**예시 데이터:**
```
id=1, order_id=1, product_id=1, quantity=2, price=45000
id=2, order_id=1, product_id=2, quantity=1, price=8900
id=3, order_id=2, product_id=1, quantity=1, price=45000
```

**관계:** 한 주문은 여러 상품을 포함할 수 있음

---

## 🔗 관계(Relationship) 정리

| 관계 | From 테이블 | To 테이블 | 타입 | 설명 |
|------|-----------|---------|------|------|
| 상품 → 속성 | products | product_attributes | 1:N | 한 상품은 여러 속성을 가짐 |
| 상품 → 리뷰 | products | reviews | 1:N | 한 상품은 여러 리뷰를 가짐 |
| 상품 → SNS링크 | products | social_links | 1:N | 한 상품은 여러 SNS 채널을 가짐 |
| 상품 ↔ 카테고리 | products | categories | M:N | 한 상품은 여러 카테고리에 속함 |
| 주문 → 주문항목 | orders | order_items | 1:N | 한 주문은 여러 상품을 포함 |
| 상품 ← 주문항목 | products | order_items | 1:N | 한 상품은 여러 주문에 포함될 수 있음 |

---

## ✨ 설계 특징

### 학습 목표 중심
- **정규화:** 3정규형을 따라 데이터 중복 최소화
- **관계 모델링:** 1:N, M:N 관계를 실제로 구현
- **외래키:** Foreign Key로 데이터 무결성 보장

### 데모 친화적
- 복잡한 권한/관리자 관리 제외
- 간단한 상태 관리 (pending, completed, cancelled)
- 필수 기능에 집중

### 확장 가능성
- 추후 결제 정보, 배송 추적, 위시리스트 등 추가 가능
- 사용자 인증 테이블 추가 시 구조 유지

---

## 🚀 SQLAlchemy ORM 매핑

각 테이블은 SQLAlchemy 모델로 매핑되어 `utils/models.py`에 정의됩니다.

```python
# 예시 구조
class Product(Base):
    __tablename__ = 'products'
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    # ... 다른 필드들

class Review(Base):
    __tablename__ = 'reviews'
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    product = relationship('Product', backref='reviews')
    # ... 다른 필드들
```

---

**작성일:** 2024-03-20
**버전:** 1.0
**타입:** 학습용 쇼핑몰 데모
