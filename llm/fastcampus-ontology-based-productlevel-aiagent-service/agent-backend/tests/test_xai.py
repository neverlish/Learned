"""XAI 엔드포인트 테스트.

``/xai/explain``, ``/xai/graph``, ``/xai/trace_path`` 의 정상 분기를 검증합니다.
``OLLAMA_MOCK=1`` 환경변수에서 실행되므로 Triage 가 외부 모델을 호출하지 않습니다.
"""

from __future__ import annotations

import os

# Triage 가 외부 ollama 를 부르지 않도록 module 로드 전에 강제
os.environ.setdefault("OLLAMA_MOCK", "1")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client() -> TestClient:
    """모듈 스코프 클라이언트 --- lifespan 이 한 번만 발동합니다."""
    with TestClient(app) as c:
        yield c


def test_xai_explain_basic(client: TestClient) -> None:
    """X1. /xai/explain/4 --- HighRated / StudentFriendly 가 채워지고 persona_match 는 None."""
    resp = client.get("/xai/explain/4")
    assert resp.status_code == 200
    body = resp.json()

    assert body["product_id"] == 4
    assert body["name"]
    assert isinstance(body["price"], (int, float))

    assert body["high_rated"]["satisfied"] is True
    assert isinstance(body["high_rated"]["reviews"], list)
    assert len(body["high_rated"]["reviews"]) >= 1

    assert body["student_friendly"]["satisfied"] is True
    assert "high_rated" in body["student_friendly"]
    assert "budget_friendly" in body["student_friendly"]

    assert body["persona_match"] is None
    assert body["counterfactual"] is None


def test_xai_explain_with_persona(client: TestClient) -> None:
    """X2. persona=student 인 경우 페르소나 체크리스트가 모두 만족 (학생 = 노트북·≤1M·평점≥4)."""
    resp = client.get("/xai/explain/4?persona=student")
    assert resp.status_code == 200
    body = resp.json()

    assert body["persona_match"] is not None
    pm = body["persona_match"]
    assert pm["persona"] == "학생"
    assert pm["matched"] is True
    assert len(pm["checks"]) == 3
    assert all(c["ok"] for c in pm["checks"])


def test_xai_explain_with_counterfactual(client: TestClient) -> None:
    """X3. counterfactual_price 가 들어오면 결과에 비교 스냅샷이 포함되고, 원본 그래프는 변하지 않습니다."""
    # 1차 호출: 반사실 가격 990,000 으로 product/1 을 시뮬레이션
    resp1 = client.get("/xai/explain/1?counterfactual_price=990000")
    assert resp1.status_code == 200
    body1 = resp1.json()
    assert body1["counterfactual"] is not None
    cf = body1["counterfactual"]
    assert "original" in cf
    assert "counterfactual" in cf
    original_price = cf["original"]["price"]
    assert cf["counterfactual"]["price"] == 990000.0

    # 2차 호출: counterfactual 없이 다시 부르면 원본 가격이 그대로여야 함
    resp2 = client.get("/xai/explain/1")
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["price"] == original_price


def test_xai_graph_depth_one(client: TestClient) -> None:
    """X4. /xai/graph/4 --- 상품 자기 자신 + 리뷰 + 카테고리 + 분류 클래스 노드가 모두 포함됩니다."""
    resp = client.get("/xai/graph/4?depth=1")
    assert resp.status_code == 200
    body = resp.json()

    nodes = body["nodes"]
    edges = body["edges"]
    assert len(nodes) > 0
    assert len(edges) > 0

    kinds = {n["kind"] for n in nodes}
    assert "product" in kinds
    assert "review" in kinds
    assert "category" in kinds
    assert "class" in kinds

    # 상품 자체 노드 ID 확인
    ids = {n["id"] for n in nodes}
    assert "product/4" in ids


def test_xai_graph_color_coding(client: TestClient) -> None:
    """X5. 모든 노드가 kind→color 매핑에 따른 color 필드를 가집니다."""
    resp = client.get("/xai/graph/4")
    assert resp.status_code == 200
    body = resp.json()

    expected = {
        "product": "#E03131",
        "review": "#1971C2",
        "category": "#2F9E44",
        "class": "#9C36B5",
        "other": "#868E96",
    }
    for n in body["nodes"]:
        assert "color" in n
        assert n["color"] == expected[n["kind"]]


def test_xai_trace_path_same_category(client: TestClient) -> None:
    """X6. product/1 -> product/3 은 같은 카테고리(노트북)를 통해 BFS 로 도달 가능합니다."""
    resp = client.post(
        "/xai/trace_path",
        json={"a": "product/1", "b": "product/3", "max_depth": 3},
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["found"] is True
    assert body["length"] >= 1
    assert len(body["path"]) == body["length"]
    # 각 단계가 predicate / target / direction 필드를 가지는지 확인
    for step in body["path"]:
        assert "predicate" in step
        assert "target" in step
        assert step["direction"] in ("→", "←")


def test_xai_explain_invalid_id(client: TestClient) -> None:
    """X7. 음수 product_id 는 400."""
    resp = client.get("/xai/explain/-1")
    assert resp.status_code == 400


def test_xai_explain_unknown_product(client: TestClient) -> None:
    """X8. 그래프에 없는 product_id 는 404."""
    resp = client.get("/xai/explain/99999")
    assert resp.status_code == 404
