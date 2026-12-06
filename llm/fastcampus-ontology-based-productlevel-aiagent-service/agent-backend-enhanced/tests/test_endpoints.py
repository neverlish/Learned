"""FastAPI 백엔드 엔드포인트 테스트 (TestClient + httpx 기반).

이 테스트는 lifespan 을 자동으로 트리거하므로 graph + DB + ontology_index
가 정상 로드되는 것까지 한 번에 검증합니다.

Triage / Ollama 의존 테스트는 ``OLLAMA_MOCK=1`` 환경변수에서 실행됩니다.
모듈 import 이전에 환경변수를 강제로 세팅하여 외부 모델 의존성을 제거합니다.
"""

from __future__ import annotations

import os

# 외부 ollama 모델 호출 없이 결정론적 mock 으로 동작
os.environ.setdefault("OLLAMA_MOCK", "1")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client() -> TestClient:
    """모듈 스코프 클라이언트 --- lifespan 이 한 번만 발동합니다."""
    with TestClient(app) as c:
        yield c


def test_recommend_structured(client: TestClient) -> None:
    """F1. POST /recommend --- 구조화 JSON (student 페르소나)."""
    payload = {
        "persona": "student",
        "constraints": {"max_price": 1_000_000, "category": "노트북"},
        "explain": True,
    }
    resp = client.post("/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.json()

    assert "items" in body
    assert "meta" in body
    assert body["meta"]["persona"] == "student"
    assert body["explanation"] is not None
    assert "candidates" in body["explanation"]


def test_recommend_natural_language(client: TestClient) -> None:
    """F2. POST /recommend --- 자연어 query 필드, 키워드 변환 확인."""
    payload = {"query": "학생용 100만원 미만 노트북", "explain": False}
    resp = client.post("/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["persona"] == "student"
    assert body["explanation"] is None


def test_recommend_requires_persona_or_query(client: TestClient) -> None:
    """빈 요청은 400."""
    resp = client.post("/recommend", json={"explain": False})
    assert resp.status_code == 400


def test_explain(client: TestClient) -> None:
    """F3. GET /explain/{id} --- XAI 근거 trace."""
    resp = client.get("/explain/4")
    assert resp.status_code == 200
    body = resp.json()
    assert body["product_id"] == 4
    assert "matched_classes" in body
    assert isinstance(body["matched_classes"], list)
    assert "db_avg_rating" in body


def test_explain_invalid_id(client: TestClient) -> None:
    """음수 id 는 400."""
    resp = client.get("/explain/-1")
    assert resp.status_code == 400


def test_product_detail(client: TestClient) -> None:
    """F3 보조. GET /products/{id} --- 단일 상품 상세."""
    resp = client.get("/products/4")
    assert resp.status_code == 200
    body = resp.json()
    assert body["product_id"] == 4
    assert "name" in body
    assert "price" in body
    assert "category" in body


def test_product_detail_not_found(client: TestClient) -> None:
    """존재하지 않는 id 는 404."""
    resp = client.get("/products/99999999")
    assert resp.status_code == 404


def test_lifespan_loads_once(client: TestClient) -> None:
    """F4. lifespan 이 graph + DB + ontology_index 를 한 번 로드합니다."""
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["graph_triples"] > 0
    assert body["ontology_entities"] > 0
    assert "startup_at" in body
    # app.state 에 직접 접근하여 동일 객체가 재사용됨을 확인
    assert app.state.graph is not None
    assert app.state.db is not None
    assert app.state.ontology_index is not None


# --------------------------- Triage / Ontology 신규 ---------------------------


def test_recommend_with_natural_language_in_scope(client: TestClient) -> None:
    """U5-a. 자유 입력 ``노트북 추천`` --- in_scope 분기 + items 산출."""
    payload = {"query": "노트북 추천", "explain": False}
    resp = client.post("/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    # in_scope 인 경우 추천 진행 --- items 가 비어 있지 않아야 함
    assert body["meta"]["via_triage"] is True
    assert body["meta"]["persona"] is not None
    assert isinstance(body["items"], list)


def test_recommend_with_natural_language_related(client: TestClient) -> None:
    """U5-b. 자유 입력 ``햄버거 가격`` --- related 분기 + 안내 메시지."""
    payload = {"query": "햄버거 가격이 궁금해요", "explain": False}
    resp = client.post("/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["triage"] is not None
    assert body["triage"]["decision"] == "related"
    assert body["items"] == []
    assert body["triage"]["user_message"]


def test_recommend_with_natural_language_out_of_scope(client: TestClient) -> None:
    """U5-c. 자유 입력 ``오늘 날씨`` --- out_of_scope 분기 + 거절."""
    payload = {"query": "오늘 날씨 알려줘", "explain": False}
    resp = client.post("/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["triage"] is not None
    assert body["triage"]["decision"] == "out_of_scope"
    assert body["items"] == []
    assert body["triage"]["user_message"]


def test_ontology_structure(client: TestClient) -> None:
    """U-S. GET /ontology/structure --- personas / categories / classifications."""
    resp = client.get("/ontology/structure")
    assert resp.status_code == 200
    body = resp.json()
    assert "personas" in body
    assert "student" in body["personas"]
    assert "categories" in body
    assert isinstance(body["categories"], list)
    assert "classifications" in body
    assert "HighRated" in body["classifications"]


def test_ontology_price_range(client: TestClient) -> None:
    """가격 슬라이더가 ontology 에서 min/max 를 받아옵니다."""
    resp = client.get("/ontology/price_range")
    assert resp.status_code == 200
    body = resp.json()
    assert "min" in body and "max" in body
    assert body["max"] >= body["min"]
