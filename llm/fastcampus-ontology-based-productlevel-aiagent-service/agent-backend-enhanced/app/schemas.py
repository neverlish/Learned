"""Pydantic 스키마 --- 레이어 경계를 타입으로 고정합니다.

이 모듈은 FastAPI 백엔드의 다섯 가지 핵심 모델을 정의합니다.

설계 의도:
    - ``IntentRequest`` 가 입력 계약 (구조화 JSON 또는 자연어).
    - ``RecommendationCandidates`` 가 Layer 1 (Reasoning) 출력.
    - ``ProductDetail`` / ``RecommendResponse`` 가 Layer 2 (Display) 출력.
    - 타입이 곧 계약 --- 다음 레이어가 무엇을 받을지 명확합니다.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# --------------------------- 입력 계약 ---------------------------


class QueryConstraints(BaseModel):
    """추론 SPARQL 의 동적 FILTER 입력으로 변환되는 제약 조건."""

    max_price: Optional[float] = Field(
        default=None, description="최대 가격 (KRW)"
    )
    min_rating: Optional[float] = Field(
        default=None, description="최소 평균 평점"
    )
    category: Optional[str] = Field(
        default=None, description="카테고리 이름 (노트북 / 태블릿 등)"
    )


class IntentRequest(BaseModel):
    """``POST /recommend`` 요청 본문.

    - ``persona`` + ``constraints`` 가 기본 (구조화 JSON).
    - ``query`` (자연어) 가 들어오면 ``parser.parse_query`` 가
      구조화 spec 으로 변환합니다.
    - ``explain=True`` 일 때만 응답에 분류 근거가 포함됩니다.
    """

    persona: Optional[str] = Field(
        default=None,
        description="페르소나 키 (student / professional / value_shopper / general)",
    )
    constraints: Optional[QueryConstraints] = None
    query: Optional[str] = Field(
        default=None, description="자연어 질의 (보조 모드)"
    )
    explain: bool = Field(default=False, description="분류 근거 동봉 여부")


# --------------------------- Layer 1 출력 ---------------------------


class Evidence(BaseModel):
    """단일 후보 상품의 분류 근거."""

    rules_fired: list[str] = Field(
        default_factory=list, description="발화한 룰 (예: HighRated, BudgetFriendly)"
    )
    review_evidence: list[dict] = Field(
        default_factory=list, description="HighRated 트리거 리뷰 목록"
    )
    price_check: str = Field(
        default="", description="가격 조건 검사 결과 메시지"
    )


class Candidate(BaseModel):
    """Layer 1 이 산출한 후보 상품 한 건."""

    product_id: int
    matched_class: str = Field(
        description="매칭된 도출 클래스 (예: StudentFriendly)"
    )
    evidence: Evidence


class RecommendationCandidates(BaseModel):
    """Layer 1 (Reasoning) 의 최종 출력."""

    items: list[Candidate]
    matched_persona: str


# --------------------------- Layer 2 출력 ---------------------------


class ProductDetail(BaseModel):
    """단일 상품의 디스플레이 정보 --- DB 직접 조회 + ontology 도출 분류."""

    product_id: int
    name: str
    price: float
    image_url: Optional[str] = None
    category: str
    rating_avg: Optional[float] = None
    n_reviews: int = 0
    classifications: list[str] = Field(
        default_factory=list,
        description="ontology 가 도출한 분류 라벨 (HighRated · BudgetFriendly · PriceAnomaly 등)",
    )


class TriageResult(BaseModel):
    """자유 입력 Triage 결과 --- 3 그라데이션 분기.

    - ``in_scope``      : ontology 안에 정확 매칭, 정상 추천 진행
    - ``related``       : 의미상 인접하나 정확한 항목 없음 (안내 메시지)
    - ``out_of_scope``  : ontology 밖 질문 (거절 안내)
    """

    decision: str = Field(description="in_scope | related | out_of_scope")
    matched_iri: Optional[str] = None
    related_class: Optional[str] = None
    user_message: str = ""
    top_k: list[dict[str, Any]] = Field(default_factory=list)
    matched_product_ids: Optional[list[int]] = Field(
        default=None,
        description="제품명 검색이 적중했을 때 선택된 product_id 목록 (예: '그램 추천' → LG 그램 시리즈)",
    )


class RecommendResponse(BaseModel):
    """``POST /recommend`` 최종 응답."""

    items: list[ProductDetail]
    explanation: Optional[dict[str, Any]] = Field(
        default=None,
        description="explain=true 일 때만 포함 (Candidate 별 evidence 모음)",
    )
    triage: Optional[TriageResult] = Field(
        default=None,
        description="자유 입력 query 가 들어왔을 때 Triage 분기 결과",
    )
    meta: dict[str, Any] = Field(default_factory=dict)


# --------------------------- XAI 스키마 ---------------------------


class HighRatedEvidence(BaseModel):
    """HighRated 분류의 트리거 리뷰 + DB 보조 통계."""

    satisfied: bool
    rule: str
    reviews: list[dict[str, Any]] = Field(default_factory=list)
    db_avg_rating: Optional[float] = None
    db_review_count: int = 0


class BudgetFriendlyEvidence(BaseModel):
    """BudgetFriendly 조건 충족 여부와 임계값."""

    satisfied: bool
    price: Optional[float] = None
    threshold: float
    rule: str


class StudentFriendlyEvidence(BaseModel):
    """StudentFriendly = HighRated ∩ BudgetFriendly 의 조합 근거."""

    satisfied: bool
    rule: str
    product: str
    name: str
    price: Optional[float] = None
    high_rated: HighRatedEvidence
    budget_friendly: BudgetFriendlyEvidence
    conclusion: str


class PersonaCheck(BaseModel):
    """페르소나 체크리스트의 단일 항목."""

    항목: str
    ok: bool
    detail: str


class PersonaMatchEvidence(BaseModel):
    """페르소나 매칭 결과 (체크리스트 + 결론)."""

    product: str
    name: str
    persona: str
    label: str
    checks: list[PersonaCheck]
    matched: bool
    conclusion: str


class CounterfactualSnapshot(BaseModel):
    """반사실 시뮬레이션 전후 분류 스냅샷."""

    price: Optional[float] = None
    high_rated: bool
    budget_friendly: bool
    student_friendly: bool


class CounterfactualResult(BaseModel):
    """가격 변경에 따른 분류 변화 비교."""

    product: str
    name: str
    original: CounterfactualSnapshot
    counterfactual: CounterfactualSnapshot
    flipped: bool
    delta_price: Optional[float] = None


class ExplanationResponse(BaseModel):
    """``GET /xai/explain/{id}`` 통합 응답."""

    product_id: int
    name: str
    price: Optional[float] = None
    high_rated: HighRatedEvidence
    student_friendly: StudentFriendlyEvidence
    persona_match: Optional[PersonaMatchEvidence] = None
    counterfactual: Optional[CounterfactualResult] = None


# --------------------------- 그래프 서브셋 스키마 ---------------------------


class GraphNode(BaseModel):
    """streamlit-agraph 노드 1 건."""

    id: str
    label: str
    kind: str = Field(description="product | review | category | class | other")
    color: str


class GraphEdge(BaseModel):
    """streamlit-agraph 간선 1 건."""

    source: str
    target: str
    label: str


class GraphSubsetResponse(BaseModel):
    """``GET /xai/graph/{id}`` 응답."""

    nodes: list[GraphNode]
    edges: list[GraphEdge]


# --------------------------- 경로 추적 스키마 ---------------------------


class PathTraceRequest(BaseModel):
    """``POST /xai/trace_path`` 요청."""

    a: str = Field(description="출발 노드 (qname 또는 IRI 또는 product/4)")
    b: str = Field(description="도착 노드 (qname 또는 IRI 또는 product/3)")
    max_depth: int = Field(default=3, ge=1, le=6)


class PathStep(BaseModel):
    """경로 1 단계."""

    predicate: str
    target: str
    direction: str = Field(description="→ 또는 ←")


class PathTraceResponse(BaseModel):
    """``POST /xai/trace_path`` 응답."""

    found: bool
    path: list[PathStep] = Field(default_factory=list)
    length: int = 0
