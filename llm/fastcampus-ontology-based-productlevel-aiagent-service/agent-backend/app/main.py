"""FastAPI 백엔드 --- 3-Layer 추천 엔진 + Triage 레이어.

엔드포인트
----------
- ``POST /recommend``  --- 페르소나 매칭 + 추천 + (옵션) Triage 분기
- ``GET  /explain/{id}`` --- 단일 상품 분류 근거 trace
- ``GET  /products/{id}`` --- 단일 상품 상세
- ``GET  /ontology/structure`` --- UI 동적 채움 메타데이터
- ``GET  /ontology/price_range`` --- 가격 슬라이더 min/max
- ``GET  /healthz`` --- 라이브 체크
- ``GET  /xai/explain/{id}`` --- 통합 XAI (HighRated · StudentFriendly · 페르소나 · 반사실)
- ``GET  /xai/graph/{id}`` --- 상품 1-hop 서브그래프 (streamlit-agraph 포맷)
- ``POST /xai/trace_path`` --- 두 노드 사이의 BFS 경로

설계 의도
---------
- ``lifespan`` 으로 graph + DB + ontology_index 를 한 번만 로드.
- 자유 입력 ``query`` 는 Triage 가 의미 판단 후 분기.
- 모든 분기는 HTTP 200 + ``triage`` 필드로 응답 (UI 가 그라데이션 처리).
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request

from . import display, ontology_index, parser, reasoning, triage as triage_mod, xai
from .schemas import (
    ExplanationResponse,
    GraphSubsetResponse,
    IntentRequest,
    PathTraceRequest,
    PathTraceResponse,
    PathStep,
    ProductDetail,
    RecommendResponse,
    TriageResult,
)


# --------------------------- lifespan ---------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """startup 에 graph + DB + ontology_index 를 한 번 로드합니다."""
    app.state.graph = reasoning.load_inferred_graph()
    app.state.db = reasoning.open_db()
    app.state.ontology_index = ontology_index.build_index(app.state.graph)
    app.state.startup_at = time.time()
    yield
    app.state.db.close()


app = FastAPI(
    title="Shopping Agent Backend",
    description="Ontology (결정) + DB (데이터) + LLM Triage 4-Layer 추천 백엔드",
    version="0.2.0",
    lifespan=lifespan,
)


# --------------------------- 엔드포인트 ---------------------------


@app.post("/recommend", response_model=RecommendResponse)
def post_recommend(request: Request, intent: IntentRequest) -> RecommendResponse:
    """페르소나 매칭 + 추천 + (옵션) 분류 근거 + Triage.

    동작 순서
    --------
    1. ``query`` 만 있는 경우 Triage 호출.
       - in_scope  -> parse_query 로 spec 변환 후 정상 흐름.
       - related / out_of_scope -> items 비어 있는 응답 + ``triage`` 필드.
    2. ``persona`` 가 있으면 Triage 생략하고 정상 흐름.
    3. 둘 다 없으면 400.
    """
    triage_result: TriageResult | None = None
    g = request.app.state.graph
    conn = request.app.state.db

    if intent.query and not intent.persona:
        idx = request.app.state.ontology_index
        triage_result = triage_mod.triage(
            intent.query,
            idx,
            name_searcher=lambda t: display.search_products_by_name(conn, t),
        )

        if triage_result.decision != "in_scope":
            # 거절 / 인접 안내 --- 추천 결과 없이 응답
            return RecommendResponse(
                items=[],
                explanation=None,
                triage=triage_result,
                meta={
                    "persona": None,
                    "n_items": 0,
                    "via_triage": True,
                },
            )

        # in_scope --- 제품명 LIKE 적중이면 페르소나 추론 건너뛰고 직접 응답.
        if triage_result.matched_product_ids:
            details = display.fetch_details(
                conn, triage_result.matched_product_ids, graph=g
            )
            return RecommendResponse(
                items=details,
                explanation=None,
                triage=triage_result,
                meta={
                    "persona": None,
                    "n_items": len(details),
                    "via_triage": True,
                    "via_name_search": True,
                },
            )

        # in_scope --- 키워드 사전으로 spec 변환 (보조 모드)
        intent = parser.parse_query(intent.query, explain=intent.explain)

    if not intent.persona:
        raise HTTPException(
            status_code=400,
            detail="persona 또는 query 중 하나는 반드시 제공되어야 합니다.",
        )

    candidates = reasoning.recommend(g, conn, intent)
    ids = [c.product_id for c in candidates.items]
    details = display.fetch_details(conn, ids, graph=g)

    explanation: dict | None = None
    if intent.explain:
        # UI 의 "왜 추천?" 토글이 사용할 evidence 묶음
        evidence_map = {
            str(c.product_id): {
                "rules_fired": c.evidence.rules_fired,
                "review_evidence": c.evidence.review_evidence,
                "price_check": c.evidence.price_check,
            }
            for c in candidates.items
        }
        explanation = {
            "matched_persona": candidates.matched_persona,
            "candidates": [c.model_dump() for c in candidates.items],
            "evidence": evidence_map,
        }

    return RecommendResponse(
        items=details,
        explanation=explanation,
        triage=triage_result,
        meta={
            "persona": candidates.matched_persona,
            "n_items": len(details),
            "via_triage": triage_result is not None,
        },
    )


@app.get("/explain/{product_id}")
def get_explain(request: Request, product_id: int) -> dict:
    """단일 상품의 분류 근거 trace --- 매칭 클래스 + 리뷰 evidence + DB 평점."""
    if product_id <= 0:
        raise HTTPException(status_code=400, detail="product_id 는 양수여야 합니다.")

    g = request.app.state.graph
    conn = request.app.state.db
    return display.fetch_explanation(g, conn, product_id)


@app.get("/products/{product_id}", response_model=ProductDetail)
def get_product(request: Request, product_id: int) -> ProductDetail:
    """단일 상품 상세 (디테일 페이지용)."""
    if product_id <= 0:
        raise HTTPException(status_code=400, detail="product_id 는 양수여야 합니다.")

    conn = request.app.state.db
    g = request.app.state.graph
    items = display.fetch_details(conn, [product_id], graph=g)
    if not items:
        raise HTTPException(
            status_code=404,
            detail=f"product_id={product_id} 상품을 찾을 수 없습니다.",
        )
    return items[0]


@app.get("/ontology/structure")
def get_ontology_structure(request: Request) -> dict:
    """UI 동적 채움용 메타데이터 --- categories / personas / classifications."""
    idx = request.app.state.ontology_index
    return idx.structure()


@app.get("/ontology/price_range")
def get_ontology_price_range(request: Request) -> dict:
    """UI 가격 슬라이더용 min/max --- DB 가 아닌 ontology 그래프에서 추출."""
    g = request.app.state.graph
    return ontology_index.get_price_range(g)


@app.get("/xai/explain/{product_id}", response_model=ExplanationResponse)
def get_xai_explain(
    request: Request,
    product_id: int,
    persona: str | None = None,
    counterfactual_price: int | None = None,
) -> ExplanationResponse:
    """단일 상품의 통합 XAI 설명 (HighRated / StudentFriendly / 페르소나 / 반사실)."""
    if product_id <= 0:
        raise HTTPException(status_code=400, detail="product_id 는 양수여야 합니다.")

    g = request.app.state.graph
    conn = request.app.state.db
    try:
        body = xai.build_explanation(
            g,
            conn,
            product_id,
            persona_key=persona,
            counterfactual_new_price=(
                float(counterfactual_price) if counterfactual_price is not None else None
            ),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ExplanationResponse(**body)


@app.get("/xai/graph/{product_id}", response_model=GraphSubsetResponse)
def get_xai_graph(
    request: Request,
    product_id: int,
) -> GraphSubsetResponse:
    """상품 한 건을 중심으로 한 1-hop 서브그래프를 streamlit-agraph 포맷으로 반환합니다."""
    if product_id <= 0:
        raise HTTPException(status_code=400, detail="product_id 는 양수여야 합니다.")

    g = request.app.state.graph
    body = xai.extract_subgraph(g, product_id)
    if not body["nodes"]:
        raise HTTPException(
            status_code=404,
            detail=f"product_id={product_id} 상품의 서브그래프가 비어 있습니다.",
        )
    return GraphSubsetResponse(**body)


@app.post("/xai/trace_path", response_model=PathTraceResponse)
def post_xai_trace_path(
    request: Request, payload: PathTraceRequest
) -> PathTraceResponse:
    """두 노드 사이의 그래프 경로를 BFS 로 찾습니다."""
    g = request.app.state.graph
    raw = xai.trace_path(g, payload.a, payload.b, max_depth=payload.max_depth)
    steps = [
        PathStep(predicate=str(p), target=str(t), direction=str(d))
        for (p, t, d) in raw
    ]
    return PathTraceResponse(
        found=len(steps) > 0,
        path=steps,
        length=len(steps),
    )


@app.get("/healthz")
def healthz(request: Request) -> dict:
    """간단 헬스 체크 + lifespan 동작 확인."""
    state = request.app.state
    idx = getattr(state, "ontology_index", None)
    return {
        "status": "ok",
        "graph_triples": len(state.graph),
        "ontology_entities": len(idx) if idx is not None else 0,
        "startup_at": state.startup_at,
    }
