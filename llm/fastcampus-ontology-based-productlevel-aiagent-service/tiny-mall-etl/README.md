# tiny-mall ETL

SearXNG를 통해 웹에서 상품 정보를 검색하고, Ollama LLM으로 정제한 후 tiny-mall 데이터베이스에 자동 등록하는 ETL 도구입니다.

## 요구사항

- Python 3.10+
- SearXNG 서버 (http://localhost:8888)
- Ollama 서버 (http://localhost:11434)

## 설치

### 1. 가상환경 설정 (uv 사용)

```bash
cd tiny-mall-etl
uv venv
source .venv/bin/activate  # macOS/Linux
# 또는
.venv\Scripts\activate  # Windows
```

### 2. 의존성 설치

```bash
uv pip install -r requirements.txt
```

또는 pip 사용:

```bash
pip install -r requirements.txt
```

## 사용법

### 대화형 모드 (기본)

```bash
python etl.py
```

상품명을 입력받아 하나씩 등록합니다.

### 단일 상품 검색 및 등록

```bash
python etl.py "아이폰 15"
python etl.py "맥북 프로 M3"
```

### 옵션

- `--model MODEL`: Ollama 모델 지정 (기본: qwen2.5:3b)
  ```bash
  python etl.py "상품명" --model llama2
  ```

- `-1` 또는 `--once`: 한 개 상품만 처리하고 종료
  ```bash
  python etl.py "상품명" --once
  ```

## 동작 흐름

1. **검색 (SearXNG)**
   - 입력된 키워드로 일반 검색 (5개 결과)
   - 가격 정보 검색
   - 스펙 정보 검색
   - 이미지 검색

2. **정제 (Ollama LLM)**
   - 검색 결과들을 LLM에 전달
   - 구조화된 상품 정보 추출:
     - 상품명
     - 카테고리 (DB에 있는 카테고리만)
     - 설명
     - 가격 (KRW 정수)
     - 이미지 URL

3. **DB 등록 (tiny-mall)**
   - products 테이블에 상품 정보 저장
   - product_categories 테이블에 카테고리 연결
   - categories 테이블에 필요하면 새 카테고리 생성

## 데이터베이스 스키마

### products 테이블
- `id`: 상품 ID (자동 증가)
- `name`: 상품명
- `description`: 상품 설명
- `price`: 가격 (NUMERIC)
- `image_url`: 이미지 URL
- `created_at`: 생성 시간
- `updated_at`: 수정 시간

### categories 테이블
- `id`: 카테고리 ID
- `name`: 카테고리명 (고유)
- `description`: 설명

### product_categories 테이블
- `product_id`: 상품 ID (FK)
- `category_id`: 카테고리 ID (FK)

## 설정

`etl.py`의 상수값을 수정하여 설정:

```python
SEARXNG_URL = "http://localhost:8888"  # SearXNG 서버 주소
OLLAMA_MODEL = "qwen2.5:3b"            # 사용할 Ollama 모델
DB_PATH = Path(__file__).parent.parent / "tiny-mall" / "db" / "tiny_mall.db"
```

## 특징

- ✅ 자동 카테고리 생성: DB에 없는 카테고리는 자동으로 생성
- ✅ 이미지 검증: 유효한 이미지 URL만 저장
- ✅ 스펙 자동 추출: 정규식을 통한 기본 스펙 추출
- ✅ LLM 정제: Ollama를 통한 고품질 정보 추출
- ✅ 오류 처리: 서버 연결 실패 시 fallback 값 사용

## 문제 해결

### SearXNG 연결 실패
```
⚠️  SearXNG 서버에 연결할 수 없습니다. (http://localhost:8888)
```
→ SearXNG 서버가 실행 중인지 확인하세요.

### Ollama 연결 실패
```
⚠️  Ollama 서버에 연결할 수 없습니다. (localhost:11434)
```
→ Ollama 서버가 실행 중인지 확인하세요.

### 카테고리 오류
```
⚠️  카테고리 'xxx'은(는) 유효하지 않습니다.
```
→ DB에 존재하는 카테고리를 사용하거나, 먼저 카테고리를 추가하세요.
