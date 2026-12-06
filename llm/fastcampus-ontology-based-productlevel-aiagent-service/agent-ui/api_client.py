"""agent-backend HTTP 클라이언트 래퍼.

설계 의도
---------
- Streamlit 페이지에서 백엔드 호출을 한 함수로 정리.
- httpx Timeout / 에러 메시지를 한 곳에서 정형화합니다.
- 환경변수 ``AGENT_BACKEND`` (default ``http://localhost:8000``) 로
  주소 교체가 가능합니다.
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

    def _get(self, path: str) -> Any:
        try:
            resp = self._client.get(path)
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

    # --------------------------- 엔드포인트 ---------------------------

    def get_ontology_structure(self) -> dict:
        """드롭다운 / 트리에 채울 메타데이터."""
        return self._get("/ontology/structure")

    def get_price_range(self) -> dict:
        """가격 슬라이더의 min / max."""
        return self._get("/ontology/price_range")

    def recommend(self, payload: dict) -> dict:
        """추천 요청 (구조화 + 자유 입력 모두 지원)."""
        return self._post("/recommend", payload)

    def explain(self, product_id: int) -> dict:
        """단일 상품 분류 근거 trace."""
        return self._get(f"/explain/{int(product_id)}")

    def healthz(self) -> dict:
        return self._get("/healthz")
