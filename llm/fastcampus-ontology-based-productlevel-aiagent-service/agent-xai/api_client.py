"""agent-backend HTTP 클라이언트 래퍼 (XAI 엔드포인트 포함).

설계 의도
---------
- agent-ui 의 ``BaseClient`` 를 그대로 가져오면서 ``/xai/*`` 엔드포인트 3 개를
  추가로 노출합니다.
- httpx Timeout / 에러 메시지를 한 곳에서 정형화합니다.
- 환경변수 ``AGENT_BACKEND`` (기본 ``http://localhost:8000``) 로 주소 교체가
  가능합니다.
"""

from __future__ import annotations

import os
from typing import Any, Optional

import httpx


DEFAULT_TIMEOUT = httpx.Timeout(30.0, connect=5.0)


class BackendError(RuntimeError):
    """agent-backend 호출 실패를 표현합니다."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"[{status_code}] {message}")
        self.status_code = status_code
        self.message = message


class BaseClient:
    """agent-backend FastAPI 호출 래퍼.

    이 클래스는 Streamlit 의 ``st.cache_resource`` 로 한 번만 만들고
    페이지 전체에서 재사용합니다 (lifespan 한 번 = client 한 번).
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: httpx.Timeout = DEFAULT_TIMEOUT,
    ) -> None:
        self.base_url = (
            base_url or os.environ.get("AGENT_BACKEND", "http://localhost:8000")
        ).rstrip("/")
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout)

    # --------------------------- HTTP 헬퍼 ---------------------------

    def _get(self, path: str, params: Optional[dict] = None) -> Any:
        try:
            resp = self._client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise BackendError(0, f"백엔드 연결 실패: {exc}") from exc
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        return resp.json()

    def _post(self, path: str, json_body: dict) -> Any:
        try:
            resp = self._client.post(path, json=json_body)
        except httpx.HTTPError as exc:
            raise BackendError(0, f"백엔드 연결 실패: {exc}") from exc
        if resp.status_code >= 400:
            raise BackendError(resp.status_code, resp.text)
        return resp.json()

    # --------------------------- 기존 엔드포인트 ---------------------------

    def get_ontology_structure(self) -> dict:
        """드롭다운 / 트리에 채울 메타데이터."""
        return self._get("/ontology/structure")

    def get_price_range(self) -> dict:
        """가격 슬라이더의 min / max."""
        return self._get("/ontology/price_range")

    def recommend(self, payload: dict) -> dict:
        """추천 요청 (구조화 + 자유 입력 모두 지원)."""
        return self._post("/recommend", payload)

    def explain(
        self,
        product_id: int,
        persona: Optional[str] = None,
        counterfactual_price: Optional[int] = None,
    ) -> dict:
        """단일 상품 통합 XAI 설명 (HighRated / StudentFriendly / 페르소나 / 반사실)."""
        params: dict[str, Any] = {}
        if persona:
            params["persona"] = persona
        if counterfactual_price is not None:
            params["counterfactual_price"] = int(counterfactual_price)
        return self._get(f"/xai/explain/{int(product_id)}", params=params or None)

    def explain_graph(self, product_id: int) -> dict:
        """상품 1-hop 서브그래프 (streamlit-agraph 포맷)."""
        return self._get(f"/xai/graph/{int(product_id)}")

    def trace_path(self, a: str, b: str, max_depth: int = 3) -> dict:
        """두 노드 사이의 그래프 경로를 BFS 로 찾습니다."""
        return self._post(
            "/xai/trace_path",
            {"a": a, "b": b, "max_depth": int(max_depth)},
        )

    def healthz(self) -> dict:
        return self._get("/healthz")
