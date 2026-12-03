# 빠른 시작 가이드

## 30초 안에 시작하기

### 1단계: uv 설치 (처음 한 번만)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2단계: 데이터베이스 경로 설정

DB 파일 위치를 지정합니다 (우선순위 순서):

**방법 1: 명령행 인자 (가장 간단)**
```bash
uv run main.py /path/to/tiny_mall.db
```

**방법 2: 환경 변수**
```bash
export TINY_MALL_DB=/path/to/tiny_mall.db
uv run main.py
```

**방법 3: 상대 경로 (프로젝트 구조 일치 시 자동)**
```
fastcampus-ontology-mall/
├── tiny-mall/db/tiny_mall.db
└── tiny-mall-semantic-layer/  ← 여기서 실행
```

### 3단계: 프로젝트 실행

```bash
cd tiny-mall-semantic-layer
uv run main.py
```

완료! 이제 메뉴에서 예제를 선택할 수 있습니다.

---

## uv란?

`uv`는 Rust로 작성된 초고속 Python 패키지 관리자입니다.

**장점:**
- pip보다 10-100배 빠름
- 자동 가상 환경 관리
- 단순한 명령어
- Python 버전 관리

**설치:**
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

---

## 자주 사용하는 명령어

### 프로젝트 설정

```bash
# 첫 실행 (자동으로 venv 생성)
uv run main.py

# 또는 수동으로 환경 설정
uv venv
source .venv/bin/activate  # 또는 .venv\Scripts\activate

# 이후 실행
python main.py
```

### 의존성 관리

```bash
# 의존성 설치
uv pip install -r requirements.txt

# 특정 패키지 추가
uv pip install package_name

# 특정 버전 설치
uv pip install 'package_name>=1.0'

# 모든 패키지 업그레이드
uv pip compile requirements.txt --upgrade
```

### 개발

```bash
# 개발 환경 설정
uv venv --python 3.11

# 개발 의존성 설치 (테스트, 린팅 등)
uv pip install -e ".[dev]"

# 테스트 실행
uv run pytest

# 코드 포맷팅
uv run black semantic_layer.py main.py

# 코드 검사
uv run ruff check .
```

---

## 프로젝트 구조

```
tiny-mall-semantic-layer/
├── semantic_layer.py      # 핵심 클래스 (926줄, 상세 한글 주석)
├── main.py               # 예제 코드 (418줄)
├── requirements.txt      # 의존성 목록
├── pyproject.toml        # 프로젝트 설정 (uv/pip 호환)
├── README.md             # 프로젝트 설명
├── USAGE.md              # 상세 사용 가이드
├── QUICKSTART.md         # 이 파일
└── .venv/               # 가상 환경 (자동 생성)
```

---

## 예제 실행

### 방법 1: CLI 대화형 메뉴

```bash
uv run main.py
```

메뉴에서 선택:
- `1`: 스키마 개요
- `2`: 단일 상품
- `3`: 관계 포함 상품
- `4`: 데이터 검증
- `5`: 모든 상품 목록
- `6`: 카테고리 통계
- `7`: 카테고리와 상품
- `8`: 주문 정보
- `0`: 모든 예제 실행
- `q`: 종료

### 방법 2: Python 스크립트로 직접 사용

```python
from semantic_layer import SemanticLayer

# DB 경로를 지정하세요
db_path = "/path/to/tiny_mall.db"

with SemanticLayer(db_path) as sl:
    # 상품 추출
    product = sl.extract_product_with_relations(product_id=1)

    # 검증
    if sl.validate_semantic_data(product):
        # JSON으로 표현
        print(sl.represent_as_json(product))
```

---

## 파이썬 버전

```bash
# 특정 Python 버전으로 실행
uv run --python 3.11 main.py

# 설치된 Python 버전 확인
uv python list

# 특정 버전 설치
uv python install 3.11
```

---

## 문제 해결

### uv 명령을 찾을 수 없음

```bash
# 경로 확인
which uv  # macOS/Linux
where uv  # Windows

# 없으면 다시 설치
curl -LsSf https://astral.sh/uv/install.sh | sh

# shell 재시작 또는
source $HOME/.cargo/env  # macOS/Linux
```

### 데이터베이스 파일을 찾을 수 없음

```bash
# DB 파일이 있는지 확인
ls -la /path/to/tiny_mall.db

# 또는 상대 경로 확인
ls -la ../tiny-mall/db/tiny_mall.db

# 없으면 seed 스크립트 실행
cd ../tiny-mall
python scripts/seed.py
```

### 가상 환경 문제

```bash
# 기존 환경 제거
rm -rf .venv

# 다시 생성
uv venv
source .venv/bin/activate
```

---

## 다음 단계

1. **기본 개념 학습**
   - README.md에서 Semantic Layer의 5단계 이해
   - USAGE.md에서 매핑 규칙 학습

2. **코드 탐색**
   - semantic_layer.py의 한글 주석 읽기
   - main.py의 예제 코드 분석

3. **확장해보기**
   - 새로운 추출 메서드 추가
   - 데이터베이스에 새로운 테이블 추가
   - 매핑 규칙 확장

4. **활용 예제**
   - 상품 검색 기능
   - 추천 시스템
   - 데이터 분석

---

## 유용한 링크

- [uv 공식 문서](https://docs.astral.sh/uv/)
- [Semantic Web (W3C)](https://www.w3.org/standards/semanticweb/)
- [RDF 개념](https://www.w3.org/RDF/)
- [Python sqlite3 문서](https://docs.python.org/3/library/sqlite3.html)

---

## 팁과 트릭

### 한 줄로 모든 예제 실행

```bash
uv run main.py <<< "0"
```

### 배경에서 실행

```bash
nohup uv run main.py > output.log 2>&1 &
```

### 디버깅 모드

```bash
# Python 대화형 모드에서 직접 사용
uv run python3 -c "
from semantic_layer import SemanticLayer
sl = SemanticLayer('/path/to/db')
product = sl.extract_product(1)
print(sl.represent_as_json(product))
"
```

---

질문이나 문제가 있으면 README.md와 USAGE.md를 참고하세요!
