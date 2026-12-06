#!/bin/bash
# tiny-mall-etl 환경 설정 스크립트

set -e

echo "🚀 tiny-mall-etl 환경 설정 시작..."

# 1. 가상환경 생성 또는 활성화
if [ ! -d ".venv" ]; then
    echo "📦 가상환경 생성 중..."
    uv venv
else
    echo "✅ 가상환경 이미 존재합니다."
fi

# 2. 가상환경 활성화
echo "🔧 가상환경 활성화..."
source .venv/bin/activate || source .venv/Scripts/activate

# 3. 의존성 설치
echo "📥 의존성 설치 중..."
uv pip install -r requirements.txt

# 4. 데이터베이스 확인
echo "🗄️  데이터베이스 확인 중..."
DB_PATH="../tiny-mall/db/tiny_mall.db"
if [ -f "$DB_PATH" ]; then
    echo "✅ 데이터베이스 파일 발견: $DB_PATH"
    # 테이블 확인
    if python3 -c "import sqlite3; con = sqlite3.connect('$DB_PATH'); con.execute('SELECT COUNT(*) FROM categories').fetchone(); print('✅ 데이터베이스 접근 OK')" 2>/dev/null; then
        echo "✅ 데이터베이스 접근 성공"
    else
        echo "⚠️  데이터베이스 접근 실패 - 경로를 확인하세요"
    fi
else
    echo "⚠️  데이터베이스 파일을 찾을 수 없습니다: $DB_PATH"
fi

echo ""
echo "✅ 설정 완료!"
echo ""
echo "📖 사용법:"
echo "  대화형 모드:       python etl.py"
echo "  단일 상품:        python etl.py '아이폰 15'"
echo "  모델 변경:        python etl.py '상품명' --model llama2"
echo "  한 개만 처리:     python etl.py '상품명' --once"
echo ""
echo "🔗 필수 서비스 (실행 확인):"
echo "  - SearXNG: http://localhost:8888"
echo "  - Ollama: http://localhost:11434"
echo ""
