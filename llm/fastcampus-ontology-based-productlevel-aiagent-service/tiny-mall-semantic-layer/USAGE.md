# 사용 가이드

## 환경 설정

### uv로 빠르게 시작 (권장)

```bash
# uv 설치
curl -LsSf https://astral.sh/uv/install.sh | sh

# 프로젝트 디렉토리로 이동
cd tiny-mall-semantic-layer

# 가상 환경 생성 및 실행
uv venv
source .venv/bin/activate  # macOS/Linux
# 또는 .venv\Scripts\activate (Windows)

# 의존성 설치
uv pip install -r requirements.txt

# 실행
python3 main.py
```

### 표준 Python 환경

```bash
# 가상 환경 생성
python3 -m venv venv
source venv/bin/activate  # macOS/Linux

# 의존성 설치
pip install -r requirements.txt

# 실행
python3 main.py
```

## 빠른 시작

### 1. 기본 사용법

```python
from semantic_layer import SemanticLayer

# Semantic Layer 초기화
sl = SemanticLayer("/path/to/tiny_mall.db")

# 상품 기본 정보 추출
product = sl.extract_product(product_id=1)

# 모든 관계 포함 추출
product_full = sl.extract_product_with_relations(product_id=1)

# 검증
if sl.validate_semantic_data(product_full):
    print("데이터 유효함")

# JSON 출력
print(sl.represent_as_json(product_full))

# DB 연결 종료
sl.close()
```

### 2. Context Manager 사용 (권장)

```python
from semantic_layer import SemanticLayer

# 자동으로 DB 연결이 종료됨
with SemanticLayer("/path/to/tiny_mall.db") as sl:
    product = sl.extract_product(product_id=1)
    print(sl.represent_as_json(product))
```

## 주요 메서드

### 데이터 추출

| 메서드 | 설명 | 반환값 |
|--------|------|--------|
| `extract_product(id)` | 상품 기본 정보 | Dict |
| `extract_product_with_relations(id)` | 관계 포함 상품 | Dict |
| `extract_all_products(with_relations)` | 모든 상품 | List[Dict] |
| `extract_category_with_products(id)` | 카테고리와 상품 | Dict |
| `extract_order_with_items(id)` | 주문과 항목 | Dict |
| `extract_category_statistics()` | 통계 정보 | Dict |

### 검증 및 표현

| 메서드 | 설명 | 반환값 |
|--------|------|--------|
| `validate_semantic_data(data)` | 의미 데이터 검증 | bool |
| `represent_as_json(data, indent=2)` | JSON 문자열 변환 | str |
| `get_schema_info()` | 스키마 정보 조회 | Dict |

## 의미 구조 예시

### 상품 구조

```json
{
  "type": "Product",
  "id": 1,
  "hasName": "아이폰 16",
  "hasPrice": {
    "value": 980000,
    "currency": "KRW"
  },
  "hasDescription": "설명...",
  "hasImage": "URL...",
  "belongsToCategory": [
    {
      "type": "Category",
      "id": 1,
      "hasName": "전자제품"
    }
  ],
  "hasAttribute": [
    {
      "propertyType": "color",
      "propertyValue": "black"
    }
  ],
  "hasReview": [
    {
      "type": "Review",
      "id": 1,
      "hasRating": 5,
      "hasComment": "좋습니다"
    }
  ]
}
```

## 실행 예제

### CLI 예제 실행

```bash
python3 main.py
```

대화형 메뉴에서 선택:
- 0: 모든 예제 실행
- 1: 스키마 개요
- 2: 단일 상품
- 3: 관계 포함 상품
- 4: 데이터 검증
- 5: 모든 상품 목록
- 6: 카테고리 통계
- 7: 카테고리와 상품
- 8: 주문 정보

### 프로그래밍 예제

```python
from semantic_layer import SemanticLayer

with SemanticLayer("/path/to/tiny_mall.db") as sl:
    # 1. 모든 상품의 평균 가격 계산
    products = sl.extract_all_products()
    avg_price = sum(p["hasPrice"]["value"] for p in products) / len(products)
    print(f"평균 가격: {avg_price:,.0f} KRW")

    # 2. 특정 카테고리의 상품 수
    category = sl.extract_category_with_products(category_id=1)
    print(f"상품 수: {len(category.get('hasProduct', []))}")

    # 3. 통계 정보 추출
    stats = sl.extract_category_statistics()
    for stat in stats["categoryStatistics"]:
        print(f"{stat['category']['hasName']}: {stat['productCount']}개")
```

## 매핑 규칙

### 클래스 매핑

| DB 테이블 | 의미 개체 | 설명 |
|----------|---------|------|
| products | Product | 판매 상품 |
| categories | Category | 상품 분류 |
| reviews | Review | 리뷰 및 평가 |
| orders | Order | 고객 주문 |
| order_items | OrderItem | 주문 항목 |
| social_links | SocialLink | 소셜 미디어 |
| product_attributes | ProductAttribute | 상품 속성 |

### 속성 매핑 (RDF 스타일)

| 의미 속성 | 설명 | 타입 |
|----------|------|------|
| hasName | 이름 | String |
| hasPrice | 가격 | Numeric |
| hasDescription | 설명 | Text |
| hasImage | 이미지 | URL |
| hasAttribute | 속성 | List |
| hasReview | 리뷰 | List |
| hasSocialLink | 소셜링크 | List |

### 관계 매핑

| 관계명 | 설명 |
|--------|------|
| belongsToCategory | 상품이 카테고리에 속함 |
| hasAttribute | 상품이 속성을 가짐 |
| hasReview | 상품이 리뷰를 가짐 |
| hasSocialLink | 상품이 소셜링크를 가짐 |
| containsOrderItem | 주문이 상품을 포함 |

## 검증 규칙

### Product 검증

- type 필드 필수: "Product"
- hasName 필수: 상품명이 있어야 함
- hasPrice > 0: 가격은 양수

### Review 검증

- hasRating 필수
- 1 <= hasRating <= 5: 평점은 1~5 범위

### OrderItem 검증

- quantity 필수
- quantity > 0: 수량은 양수

## 오류 처리

```python
from semantic_layer import SemanticLayer
from pathlib import Path

db_path = "/path/to/tiny_mall.db"

# DB 파일 확인
if not Path(db_path).exists():
    print(f"DB 파일 없음: {db_path}")
    exit(1)

try:
    with SemanticLayer(db_path) as sl:
        product = sl.extract_product(999)  # 존재하지 않는 ID
        if product is None:
            print("상품을 찾을 수 없습니다")
        else:
            if sl.validate_semantic_data(product):
                print(sl.represent_as_json(product))
            else:
                print("데이터 검증 실패")
except Exception as e:
    print(f"오류: {e}")
```

## 성능 고려사항

- `extract_all_products(with_relations=True)`: 시간이 오래 걸림
  - 각 상품마다 여러 쿼리 실행
  - 데이터 량이 많으면 주의

- 권장사항:
  - 대량 데이터: `with_relations=False` 사용
  - 필요한 상품만 추출
  - 배치 처리 시 Context Manager 사용

## 확장하기

### 새로운 메서드 추가

```python
class SemanticLayer:
    def extract_product_by_name(self, name: str):
        """상품명으로 상품 검색"""
        self.cursor.execute(
            "SELECT id FROM products WHERE name LIKE ?",
            (f"%{name}%",)
        )
        results = [row["id"] for row in self.cursor.fetchall()]
        return [self.extract_product(pid) for pid in results]
```

### 새로운 매핑 규칙 추가

`_define_mappings()` 메서드의 `semantic_mappings` 사전에 추가:

```python
"new_relation": {
    "source_table": "table1",
    "target_table": "table2",
    "relation_name": "relatesTo",
    "description": "설명"
}
```

## 학습 자료

- RDF (Resource Description Framework): 의미론적 웹의 기초
- 온톨로지(Ontology): 개념과 관계의 형식적 표현
- 의미층(Semantic Layer): DB와 응용 프로그램 사이의 추상화층
