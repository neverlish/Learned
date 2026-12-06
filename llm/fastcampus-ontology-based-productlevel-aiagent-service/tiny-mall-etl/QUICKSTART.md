# tiny-mall-etl 빠른 시작 가이드

## 1️⃣ 초기 설정 (처음 한 번만)

```bash
cd tiny-mall-etl
chmod +x setup.sh
./setup.sh
```

또는 수동으로:

```bash
cd tiny-mall-etl
uv venv
source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

## 2️⃣ 필수 서비스 실행

다른 터미널에서 각각 실행:

### SearXNG 시작
```bash
# 프로젝트 루트에서
cd ../searxng
docker-compose up  # 또는 해당 실행 방법
```

### Ollama 시작
```bash
ollama serve
```

모델 설치 (처음 한 번):
```bash
ollama pull qwen2.5:3b
# 또는 다른 모델
ollama pull llama2
```

## 3️⃣ 상품 수집 시작

### 방법 1: 대화형 모드 (추천)
```bash
source .venv/bin/activate  # 필요시
python etl.py
```

상품명을 입력하고 엔터하면 자동으로 수집 및 등록합니다.

### 방법 2: 명령줄 인자
```bash
python etl.py "아이폰 15"
python etl.py "맥북 프로 M3" --model llama2
python etl.py "갤럭시 버즈" --once
```

## 4️⃣ 진행 상황 모니터링

다른 터미널에서 DB 확인:

```bash
sqlite3 tiny-mall/db/tiny_mall.db
sqlite> SELECT COUNT(*) FROM products;
sqlite> SELECT name, price, category_id FROM products ORDER BY created_at DESC LIMIT 5;
```

## 🔍 예제 실행

```bash
# 대화형 모드로 시작
$ python etl.py
tiny-mall 상품 수집 CLI (Ollama 정제) (종료: Ctrl+C)

🤖 상품명 입력: 갤럭시 S24

🔍 '갤럭시 S24' 검색 중...
   🖼️  이미지 검색 중...
   💰 가격 정보 검색 중...
   ⚙️  스펙 정보 검색 중...
   5개 결과 수집 완료.
🤖 Ollama(qwen2.5:3b)로 상품 정보 정제 중...

📊 수집 결과:
   상품명:   삼성 갤럭시 S24
   가격:     ₩1,299,000
   카테고리: 스마트폰
   설명:     삼성의 최신 플래그십 스마트폰. AI 기능과 고성능 카메라를 탑재했습니다.
   이미지:   https://example.com/galaxy-s24.jpg

  ✅ [42] 삼성 갤럭시 S24  ₩1,299,000

다른 상품 등록하시겠습니까? (y/n): y

🤖 상품명 입력:
```

## ⚡ 빠른 팁

### 모델 변경 (더 빠른 처리)
```bash
python etl.py "상품명" --model orca-mini
```

### 한 번만 실행하고 종료
```bash
python etl.py "상품명" --once
```

### 여러 상품 한 번에 등록
```bash
# 스크립트로 만들기
for product in "아이폰 15" "갤럭시 S24" "픽셀 8"; do
  python etl.py "$product" --once
done
```

## 🐛 문제 해결

| 문제 | 해결책 |
|------|--------|
| `SearXNG 서버에 연결할 수 없습니다` | SearXNG가 http://localhost:8888에서 실행 중인지 확인 |
| `Ollama 서버에 연결할 수 없습니다` | Ollama가 localhost:11434에서 실행 중인지 확인 |
| `ImportError: No module named 'requests'` | `pip install -r requirements.txt` 실행 |
| `카테고리 'xxx'은 유효하지 않습니다` | DB에 해당 카테고리가 없음. 먼저 추가하세요 |

## 📊 성공적인 등록 확인

```bash
sqlite3 tiny-mall/db/tiny_mall.db
sqlite> .headers on
sqlite> .mode column
sqlite> SELECT id, name, price FROM products ORDER BY created_at DESC LIMIT 10;
sqlite> SELECT DISTINCT p.name, c.name as category FROM products p
        JOIN product_categories pc ON p.id = pc.product_id
        JOIN categories c ON pc.category_id = c.id;
```

## 📝 로그 기록

상품 등록 기록을 파일에 저장:

```bash
python etl.py "상품명" 2>&1 | tee -a logs/etl_$(date +%Y%m%d_%H%M%S).log
```
