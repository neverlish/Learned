# Tiny Mall Semantic Extractor

## 개요

이 프로젝트는 `tiny-mall/db/tiny_mall.db` SQLite 데이터베이스에서 상품의 **용도(purpose)** 와 **상황(situation)** 키워드를 자동으로 추출하는 도구입니다.

상품명과 설명이 충분하지 않을 때는 **SearXNG** 검색 엔진에서 추가 정보를 수집하고, **Ollama LLM** 을 사용하여 의미 있는 키워드를 추출합니다.

## 목표

1. 비정형 상품 텍스트에서 의미론적 정보 추출
2. 상품의 실제 사용 목적과 상황 파악
3. 부족한 정보는 외부 검색으로 보충
4. 구조화된 의미 데이터 생성

## 주요 기능

### 1. 상품명 파싱
- 괄호 안의 옵션 자동 추출
- 색상, 용량(GB/TB), 세대(M1, M2 등) 인식
- 모델명, 옵션 정보 추출

예시:
```
"아이폰 16 (검정, 256GB)"
→ color: "검정", storage: "256GB"

"맥북 프로 (M4 Pro, 32GB, 실버)"
→ generation: "M4 Pro", storage: "32GB", color: "실버"
```

### 2. 설명 부족 감지 및 보충
- 설명이 없거나 50자 미만이면 자동 감지
- SearXNG에서 용도/상황 관련 텍스트 검색
- 최대 3개의 검색 결과 수집

### 3. Ollama LLM을 이용한 의미 추출
- **용도(Purpose)**: 상품의 사용 목적
  - 예: 영상편집, 학습용, 업무용, 게이밍
- **상황(Situation)**: 상품의 사용 환경
  - 예: 재택, 카페, 이동중, 출장
- **키워드(Keywords)**: 상품의 특성
  - 예: 고성능, 휴대용, 대화면

### 4. 결과 JSON 저장
구조화된 데이터를 JSON으로 저장하여 후속 분석에 활용

## 데이터베이스 스키마

### 사용하는 테이블

- **products**: 상품 기본 정보
  - id, name, description, price, image_url, created_at, updated_at

- **product_attributes**: 상품 속성 정보
  - id, product_id, attribute_name, attribute_value, sort_order

## 필수 요구사항

### 1. Ollama 설치 및 실행

```bash
# Ollama 설치 (macOS)
brew install ollama

# 또는 https://ollama.ai 에서 다운로드

# Ollama 서버 실행
ollama serve
```

### 2. Ollama 모델 다운로드

```bash
ollama pull qwen2.5:3b
```

다른 모델도 사용 가능:
- `ollama pull llama2` - Meta Llama 2
- `ollama pull mistral` - Mistral
- `ollama pull neural-chat` - Neural Chat

### 3. SearXNG 설정 (선택사항)

SearXNG가 없으면 보충 수집이 작동하지 않지만, 나머지 기능은 정상 작동합니다.

#### Docker로 SearXNG 실행

```bash
docker run -d \
  -p 8888:8080 \
  --name searxng \
  -e BASE_URL=http://localhost:8888 \
  searxng/searxng
```

#### 또는 로컬 설치

```bash
git clone https://github.com/searxng/searxng.git
cd searxng
pip install -r requirements.txt
python -m searxng.server
```

## 설치

### 1. 의존성 설치

```bash
# uv 사용 (권장)
uv pip install -r requirements.txt

# 또는 pip 사용
pip install -r requirements.txt
```

### 2. 선택: 환경 변수 설정

```bash
# .env.example을 참고하여 .env 파일 생성
cp .env.example .env

# 필요시 경로 수정
export TINY_MALL_DB=/path/to/tiny_mall.db
export SEARXNG_URL=http://localhost:8888/search
export OLLAMA_MODEL=qwen2.5:3b
```

## 사용 방법

### 기본 실행

```bash
python semantic_extractor.py
```

### 명령행 옵션

```bash
# 처음 10개 상품만 처리
python semantic_extractor.py --limit 10

# DB 경로 지정
python semantic_extractor.py --db-path /path/to/tiny_mall.db

# SearXNG URL 변경
python semantic_extractor.py --searxng http://localhost:8888/search

# Ollama 모델 변경
python semantic_extractor.py --model llama2

# 모든 옵션 조합
python semantic_extractor.py \
  --limit 5 \
  --db-path ./tiny_mall.db \
  --searxng http://localhost:8888/search \
  --model qwen2.5:3b
```

### DB 경로 설정 방법

경로 설정 우선순위:
1. 명령행 인자: `--db-path /path/to/db.db`
2. 환경 변수: `export TINY_MALL_DB=/path/to/db.db`
3. 상대 경로: `../tiny-mall/db/tiny_mall.db`
4. 현재 디렉토리: `./tiny_mall.db`

## 출력 결과

### JSON 구조

```json
[
  {
    "product_id": 1,
    "name": "아이폰 16",
    "price": 980000,
    "parsed_options": {
      "raw_options": ["검정", "256GB"],
      "color": "검정",
      "storage": "256GB",
      "generation": null,
      "model": null
    },
    "original_description": "최신 아이폰...",
    "attributes": [
      {
        "attribute_name": "color",
        "attribute_value": "black"
      }
    ],
    "supplemented": false,
    "extra_text": "",
    "purpose": ["영상촬영", "일상용", "영상편집"],
    "situation": ["외출", "일상", "이동중"],
    "keywords": ["고성능", "휴대용", "고화질카메라"],
    "extracted_at": "2026-03-21T17:00:00.000000"
  }
]
```

## 처리 흐름

```
상품 로드
   ↓
상품명 파싱 (색상, 용량, 세대)
   ↓
설명 충분성 판단
   ├─ 충분 → LLM 직접 추출
   └─ 부족 → SearXNG 보충 수집 → LLM 추출
   ↓
용도/상황/키워드 추출
   ↓
결과 JSON 저장
   ↓
통계 출력
```

## 성능 고려사항

- **처리 시간**: 상품당 약 2-5초 (SearXNG + LLM)
- **API 딜레이**: 과부하 방지를 위해 요청 간 2초 대기
- **메모리**: 상품 수에 따라 선형 증가
- **대량 처리**: `--limit`으로 소규모 테스트 후 전체 처리 권장

## 문제 해결

### Ollama 연결 실패

```
오류: Ollama 서버에 연결할 수 없습니다
```

해결:
```bash
# Ollama 서버 실행 확인
ollama serve

# 다른 터미널에서 모델 확인
ollama list
```

### SearXNG 연결 실패

```
경고: SearXNG 서버에 연결할 수 없습니다
```

해결:
```bash
# Docker로 실행
docker run -d -p 8888:8080 searxng/searxng

# 또는 로컬 설치 후 실행
python -m searxng.server
```

### JSON 파싱 오류

```
경고: JSON 파싱 실패. 기본값 사용.
```

해결:
- Ollama 모델을 더 강력한 것으로 변경
- 프롬프트 온도 값 조정
- 모델 재다운로드

## 파일 구조

```
tiny-mall-semantic-extractor/
├── semantic_extractor.py    # 메인 추출 스크립트
├── requirements.txt         # 의존성
├── README.md               # 이 파일
├── QUICKSTART.md           # 빠른 시작 가이드
├── .env.example            # 환경 변수 예제
└── data/                   # 출력 디렉토리
    └── semantic_keywords.json  # 추출 결과
```

## 다음 단계

1. **결과 분석**
   - `data/semantic_keywords.json` 분석
   - 용도/상황별 상품 그룹화
   - 통계 생성

2. **결과 활용**
   - 추천 시스템 개선
   - 검색 기능 강화
   - 카테고리화 자동화

3. **모델 개선**
   - 더 강력한 Ollama 모델 사용
   - 프롬프트 최적화
   - 도메인 특화 모델 학습

## 참고

- [Ollama 공식 문서](https://ollama.ai)
- [SearXNG 공식 문서](https://docs.searxng.org)
- [Tiny Mall Semantic Layer](../tiny-mall-semantic-layer)

## 라이선스

MIT License
