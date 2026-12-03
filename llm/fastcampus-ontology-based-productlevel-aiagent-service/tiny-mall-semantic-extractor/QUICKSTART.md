# 빠른 시작 가이드

## 30초 안에 시작하기

### 1단계: 필수 요구사항 확인

```bash
# Ollama 설치 및 실행 (필수)
ollama serve

# 다른 터미널에서:
ollama pull qwen2.5:3b
```

### 2단계: 의존성 설치

```bash
cd tiny-mall-semantic-extractor

# uv 사용 (권장)
uv pip install -r requirements.txt

# 또는 pip 사용
pip install -r requirements.txt
```

### 3단계: 실행

```bash
python semantic_extractor.py
```

완료! 처리 진행 상황을 확인할 수 있습니다.

---

## 상세 설정

### 사전 요구사항

#### Ollama 설치

```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Windows
# https://ollama.ai 에서 다운로드
```

#### Ollama 서버 실행

```bash
# 터미널 1에서 서버 실행
ollama serve

# 터미널 2에서 모델 다운로드
ollama pull qwen2.5:3b

# 다시 터미널 1에서 서버 실행 중 확인
# "Llama server is running" 메시지 표시
```

#### SearXNG 설정 (선택사항)

SearXNG가 없으면 보충 수집이 작동하지 않습니다.

```bash
# Docker로 실행 (권장)
docker run -d \
  -p 8888:8080 \
  --name searxng \
  searxng/searxng

# 또는 로컬 설치
pip install searxng
python -m searxng.server
```

---

## 실행 방법

### 기본 실행

```bash
python semantic_extractor.py
```

### 처음 N개 상품만 처리

```bash
# 처음 5개 상품만 처리 (테스트용)
python semantic_extractor.py --limit 5

# 처음 100개 처리
python semantic_extractor.py --limit 100
```

### DB 경로 지정

```bash
# 명령행
python semantic_extractor.py --db-path /path/to/tiny_mall.db

# 또는 환경 변수
export TINY_MALL_DB=/path/to/tiny_mall.db
python semantic_extractor.py
```

### 모든 옵션 조합

```bash
python semantic_extractor.py \
  --limit 10 \
  --db-path ./tiny_mall.db \
  --searxng http://localhost:8888/search \
  --model qwen2.5:3b
```

---

## DB 경로 자동 감지

자동 감지 순서:

1. 환경 변수 `TINY_MALL_DB`
2. 상대 경로 `../tiny-mall/db/tiny_mall.db`
3. 현재 디렉토리 `./tiny_mall.db`

경로가 없으면 오류 메시지와 함께 설정 방법을 표시합니다.

---

## 결과 확인

### 출력 파일

```bash
data/semantic_keywords.json
```

### 결과 구조

```json
{
  "product_id": 1,
  "name": "상품명",
  "purpose": ["용도1", "용도2", ...],
  "situation": ["상황1", "상황2", ...],
  "keywords": ["키워드1", "키워드2", ...]
}
```

### 결과 분석

```bash
# JSON 파일 보기
cat data/semantic_keywords.json | python -m json.tool

# 또는 Python으로 분석
python -c "
import json
with open('data/semantic_keywords.json') as f:
    data = json.load(f)
    for item in data[:3]:
        print(f\"{item['name']}: {item['purpose']}\")
"
```

---

## 모델 선택

### qwen2.5:3b (권장)

```bash
ollama pull qwen2.5:3b
python semantic_extractor.py --model qwen2.5:3b
```

**장점**: 빠름, 한국어 지원 우수
**추천**: 일반 사용

### llama2 (강력)

```bash
ollama pull llama2
python semantic_extractor.py --model llama2
```

**장점**: 성능 우수, 문맥 이해 잘함
**추천**: 정확도 중요할 때

### mistral (균형)

```bash
ollama pull mistral
python semantic_extractor.py --model mistral
```

**장점**: 빠르면서도 우수한 성능
**추천**: 균형있는 선택

---

## 트러블슈팅

### Ollama 연결 불가

```
오류: Ollama 서버에 연결할 수 없습니다
```

해결:
```bash
# 1. Ollama 실행 확인
ollama serve

# 2. 모델 설치 확인
ollama list

# 3. 포트 확인 (기본: 11434)
netstat -tlnp | grep 11434
```

### SearXNG 연결 불가

```
경고: SearXNG 서버에 연결할 수 없습니다
```

해결:
```bash
# 1. SearXNG 실행
docker run -d -p 8888:8080 searxng/searxng

# 2. 정상 작동 확인
curl http://localhost:8888/search?q=test&format=json

# 3. URL 변경
python semantic_extractor.py --searxng http://localhost:8888/search
```

### JSON 파싱 오류

```
경고: JSON 파싱 실패. 기본값 사용.
```

해결:
```bash
# 1. 더 강력한 모델 사용
python semantic_extractor.py --model llama2

# 2. 모델 재설치
ollama pull qwen2.5:3b
```

### 메모리 부족

큰 데이터셋 처리 시:
```bash
# --limit으로 배치 처리
for i in {0..10}; do
  python semantic_extractor.py --limit 10
done
```

---

## 성능 팁

### 빠르게 처리

```bash
# 가장 빠른 모델 사용
ollama pull neural-chat
python semantic_extractor.py --model neural-chat --limit 100
```

### 정확하게 처리

```bash
# 강력한 모델, 낮은 온도
python semantic_extractor.py --model llama2 --limit 50
```

### 균형있게 처리

```bash
# 기본 모델, 중간 수량
python semantic_extractor.py --limit 50
```

---

## 다음 단계

1. **README.md** 읽기: 상세 설명 및 기능
2. **결과 분석**: `data/semantic_keywords.json` 검토
3. **모델 최적화**: 프롬프트 조정, 모델 변경
4. **결과 활용**: 추천 시스템, 검색 기능 연동

---

## 유용한 명령어

### 모든 설치된 모델 확인

```bash
ollama list
```

### 특정 모델 삭제

```bash
ollama rm qwen2.5:3b
```

### 모델 크기 축소

```bash
# 1.1GB (빠름)
ollama pull neural-chat:latest

# 3.8GB (균형)
ollama pull mistral:latest

# 7.4GB (강력)
ollama pull llama2:latest
```

### 결과 포맷팅

```bash
# JSON 보기 좋게 출력
python -m json.tool < data/semantic_keywords.json

# CSV로 변환
python -c "
import json, csv
with open('data/semantic_keywords.json') as f:
    data = json.load(f)
with open('output.csv', 'w', newline='', encoding='utf-8') as out:
    writer = csv.DictWriter(out, ['product_id', 'name', 'purpose', 'situation'])
    writer.writeheader()
    for item in data:
        writer.writerow({
            'product_id': item['product_id'],
            'name': item['name'],
            'purpose': '|'.join(item.get('purpose', [])),
            'situation': '|'.join(item.get('situation', []))
        })
"
```

---

즐거운 학습과 사용을 기원합니다!
