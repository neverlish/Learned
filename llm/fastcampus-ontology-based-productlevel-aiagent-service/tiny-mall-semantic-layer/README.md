# Tiny Mall Semantic Layer

## 개요

이 프로젝트는 `tiny-mall/db/tiny_mall.db` SQLite 데이터베이스에서 의미 있는 데이터 구조(Semantic Layer)를 추출하는 파이썬 코드입니다.

정형화된 관계형 데이터베이스(RDBMS)의 데이터를 의미론적으로 풍부한 표현으로 변환하여 AI 시스템, 검색 엔진, 데이터 분석에 활용할 수 있게 합니다.

## 목표

1. DB 스키마에서 의미 구조 파악
2. 테이블 → 개체(Entity), 컬럼 → 속성(Property), 외래키 → 관계(Relation)로 매핑
3. 의미 있는 JSON 구조로 데이터 변환
4. 추출된 데이터 검증

## 주요 학습 내용

### Semantic Layer의 5단계

1. **매핑 규칙 정의 (Mapping Definition)**
   - 테이블 → 개체 유형 (Class Mapping)
   - 컬럼 → 의미 속성 (Property Mapping)
   - 관계 구조 정의 (Relation Mapping)
   - 데이터 규칙 정의 (Rule Mapping)

2. **데이터 추출 (Extraction)**
   - DB에서 데이터 읽기 (읽기만, 수정 금지)
   - 개별 엔티티 추출

3. **관계 포함 추출 (Relation Extraction)**
   - 엔티티 간의 모든 관계 포함
   - 중첩된 구조 생성

4. **검증 (Validation)**
   - 필수 필드 확인
   - 데이터 규칙 검증
   - 데이터 타입 검증

5. **표현 (Representation)**
   - JSON 형식으로 의미 구조 표현
   - 외부 시스템과 호환 가능한 형식

## 데이터베이스 스키마

### 핵심 테이블

- **products**: 상품 정보 (id, name, description, price, image_url)
- **categories**: 상품 분류 (id, name, description)
- **product_categories**: 상품-카테고리 매핑 (many-to-many)
- **reviews**: 상품 리뷰 (id, product_id, rating, comment)
- **social_links**: 소셜 미디어 링크 (id, product_id, platform, url)
- **product_attributes**: 상품 속성 (id, product_id, attribute_name, attribute_value)
- **orders**: 주문 정보 (id, order_date, total_price, status)
- **order_items**: 주문 상세 (id, order_id, product_id, quantity, price)

## 사용 방법

### 기본 사용법

```python
from semantic_layer import SemanticLayer

# 초기화
semantic_layer = SemanticLayer("/path/to/tiny_mall.db")

# 단일 상품 추출
product = semantic_layer.extract_product(product_id=1)

# 관계를 포함한 완전한 추출
product_full = semantic_layer.extract_product_with_relations(product_id=1)

# 검증
is_valid = semantic_layer.validate_semantic_data(product_full)

# JSON 표현
json_str = semantic_layer.represent_as_json(product_full)
print(json_str)

# 닫기
semantic_layer.close()
```

### 고급 기능

```python
# 모든 상품 추출
all_products = semantic_layer.extract_all_products()

# 카테고리별 상품 추출
products_by_category = semantic_layer.extract_products_by_category(category_id=1)

# 리뷰 포함 추출
product_with_reviews = semantic_layer.extract_product_with_reviews(product_id=1)

# 주문 정보 추출
order = semantic_layer.extract_order_with_items(order_id=1)

# 통계 정보 추출
stats = semantic_layer.extract_category_statistics()
```

## 의미 구조 예시

### 추출된 상품 JSON 구조

```json
{
  "type": "Product",
  "id": 1,
  "hasName": "iPhone 16",
  "hasPrice": {
    "value": 1299000,
    "currency": "KRW"
  },
  "hasDescription": "최신 애플 아이폰",
  "hasImage": "https://...",
  "hasAttribute": [
    {
      "propertyType": "color",
      "propertyValue": "black"
    },
    {
      "propertyType": "storage",
      "propertyValue": "256GB"
    }
  ],
  "hasReview": [
    {
      "type": "Review",
      "rating": 5,
      "comment": "좋습니다"
    }
  ],
  "belongsToCategory": [
    {
      "type": "Category",
      "id": 1,
      "hasName": "Electronics"
    }
  ],
  "hasSocialLink": [
    {
      "type": "SocialLink",
      "platform": "instagram",
      "url": "https://..."
    }
  ]
}
```

## 특징

- **의미론적 표현**: RDF/RDF-S 개념을 차용한 의미론적 표현
- **중첩 구조**: 엔티티 간의 계층적 관계를 효과적으로 표현
- **검증**: 추출된 데이터의 무결성 검증
- **확장 가능**: 새로운 엔티티 유형과 관계 추가 용이
- **읽기 전용**: DB 데이터 보호 (쓰기 작업 없음)

## 설치 및 실행

### uv를 사용한 설치 (권장)

```bash
# uv 설치 (아직 설치하지 않았다면)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 프로젝트 디렉토리로 이동
cd tiny-mall-semantic-layer

# 가상 환경 생성 및 의존성 설치
uv venv
source .venv/bin/activate  # macOS/Linux
# 또는
.venv\Scripts\activate  # Windows

# 의존성 설치 (현재는 외부 의존성 없음)
uv pip install -r requirements.txt

# 메인 스크립트 실행
python main.py
```

### 표준 pip 사용

```bash
# 가상 환경 생성
python3 -m venv venv
source venv/bin/activate  # macOS/Linux

# 의존성 설치
pip install -r requirements.txt

# 메인 스크립트 실행
python main.py
```

## 데이터베이스 경로 설정

DB 파일 위치를 지정하는 방법 (우선순위 순서):

### 1. 명령행 인자 (가장 간단)

```bash
python main.py /path/to/tiny_mall.db
```

### 2. 환경 변수

```bash
# 일회성
TINY_MALL_DB=/path/to/tiny_mall.db python main.py

# 또는 영구 설정
export TINY_MALL_DB=/path/to/tiny_mall.db
python main.py
```

### 3. 상대 경로 (권장)

프로젝트가 다음 구조라면:
```
fastcampus-ontology-mall/
├── tiny-mall/
│   └── db/
│       └── tiny_mall.db
└── tiny-mall-semantic-layer/
    ├── main.py
    └── semantic_layer.py
```

그냥 실행하면 자동으로 `../tiny-mall/db/tiny_mall.db`를 찾습니다:

```bash
python main.py
```

### 4. 현재 디렉토리에 복사

```bash
cp /path/to/tiny_mall.db ./tiny_mall.db
python main.py
```


## 파일 구조

```
tiny-mall-semantic-layer/
├── requirements.txt        # 의존성 목록
├── README.md              # 이 문서
├── semantic_layer.py      # 핵심 Semantic Layer 클래스
└── main.py               # 실행 예제
```

## 학습 포인트

1. **데이터베이스 설계 이해**: RDBMS의 정규화와 관계형 구조
2. **의미론 개념**: 온톨로지(Ontology)의 기본 개념
3. **데이터 변환**: 정형 데이터를 의미 구조로 변환하는 기법
4. **파이썬 프로그래밍**: sqlite3, JSON, 타입 힌팅 등
5. **소프트웨어 설계**: 계층적 아키텍처와 책임 분리

## 참고

이 프로젝트는 `../course-fc-shopping-agent/scripts/part02/semantic_layer_practice.py`의 패턴을 기반으로 하며, 실제 tiny-mall 데이터베이스 스키마에 맞게 확장되었습니다.
