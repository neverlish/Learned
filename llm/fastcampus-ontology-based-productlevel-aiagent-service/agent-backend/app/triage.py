"""Triage --- 자유 입력 텍스트의 의미 판단.

설계 의도
---------
- 1차: ontology 임베딩 인덱스에서 top-k 후보를 조회합니다.
- 2차: top-1 점수 기준으로 in_scope / out_of_scope / 중간(related) 분기.
- 중간 영역만 LLM 을 호출하여 비용을 절약합니다.

threshold 기본값
- 0.70 이상 -> in_scope
- 0.25 미만 -> out_of_scope
- 그 사이는 LLM 호출 -> related / in_scope / out_of_scope 중 하나
"""

from __future__ import annotations

from typing import Callable, Optional

from . import ollama_client
from .ontology_index import OntologyIndex
from .schemas import TriageResult


HIGH_THRESHOLD_DEFAULT = 0.70
LOW_THRESHOLD_DEFAULT = 0.25


def _format_top_k(top_k: list[dict]) -> str:
    """LLM 시스템 메시지에 박을 후보 목록을 포맷합니다."""
    lines: list[str] = []
    for i, e in enumerate(top_k, start=1):
        lines.append(
            f"{i}. label={e['label']} kind={e['kind']} score={e['score']:.3f}"
        )
    return "\n".join(lines)


def llm_judge(text: str, top_k: list[dict]) -> TriageResult:
    """중간 영역 텍스트를 LLM 으로 판단합니다.

    LLM 의 JSON 응답 키: ``decision``, ``related_class``, ``user_message``.
    """
    system = (
        "사용자 질문의 \"주제 (대상 명사)\" 가 다음 ontology 항목 중 하나와 직접 "
        "매칭되는지 판단합니다.\n"
        "in_scope 판정 규칙: 질문의 주제 명사가 후보 라벨 (kind=category 또는 "
        "kind=derived) 와 의미적으로 같아야 합니다.\n"
        "페르소나 (kind=persona) 만 매칭되었다면 in_scope 가 아닙니다 --- "
        "예: \"개발자에게 맞는 햄버거\" 는 햄버거가 주제이고, 개발자는 페르소나 "
        "수식어이므로 out_of_scope (또는 related) 입니다.\n"
        "ontology 안에 인접 항목이 있으면 related, 완전히 무관하면 out_of_scope.\n\n"
        "ontology 후보 (top-k):\n"
        f"{_format_top_k(top_k)}\n\n"
        "JSON 으로만 답합니다: "
        '{"decision": "in_scope|related|out_of_scope", '
        '"related_class": "<라벨 또는 null>", '
        '"user_message": "<한국어 한 문장>"}'
    )
    parsed = ollama_client.chat_json(system=system, user=text)
    decision = parsed.get("decision", "out_of_scope")
    if decision not in {"in_scope", "related", "out_of_scope"}:
        decision = "out_of_scope"
    related_class = parsed.get("related_class")
    if isinstance(related_class, str) and related_class.lower() == "null":
        related_class = None

    matched_iri: Optional[str] = None
    if top_k:
        matched_iri = top_k[0].get("iri")

    return TriageResult(
        decision=decision,
        matched_iri=matched_iri,
        related_class=related_class,
        user_message=str(parsed.get("user_message") or ""),
        top_k=top_k,
    )


def _enforce_shopping_subject(
    result: TriageResult, text: str, top_k: list[dict], index: OntologyIndex
) -> TriageResult:
    """양방향 안전 가드.

    1. in_scope 인데 텍스트에서 \"주제 위치\" 의 카테고리 / 도출 라벨을
       찾을 수 없으면 페르소나 수식어만 매칭된 의심 케이스로 보고
       ``related`` 로 강등합니다 (예: \"햄버거와 맞는 개발자\",
       \"노트북용 햄버거\").
    2. 반대로 LLM 이 ``related`` 로 보수적으로 판정했지만 주제 위치에
       라벨이 명시적으로 들어 있으면 ``in_scope`` 로 승격합니다
       (예: \"개발자가 사용하는 노트북\").
    3. ``out_of_scope`` 는 임베딩 점수가 매우 낮아 의도 자체가 명확하지
       않으므로 substring 매칭으로 끌어올리지 않습니다.

    수식어 패턴 (\"노트북용\", \"노트북에 맞는\") 판정은
    ``OntologyIndex.find_subject_in_text`` 한 곳에 모여 있으므로 본 가드는
    그 결과만 신뢰합니다.
    """
    subject = index.find_subject_in_text(text)

    if result.decision == "in_scope" and subject is None:
        return TriageResult(
            decision="related",
            matched_iri=result.matched_iri,
            related_class=result.related_class,
            user_message=(
                "쇼핑 주제 (카테고리 · 분류) 가 명확하지 않습니다. "
                "노트북 / 태블릿 같은 구체적인 카테고리를 함께 알려주시기 바랍니다."
            ),
            top_k=top_k,
        )

    if result.decision == "related" and subject is not None:
        label = subject["label"]
        return TriageResult(
            decision="in_scope",
            matched_iri=subject.get("iri") or result.matched_iri,
            related_class=label,
            user_message=f"'{label}' 와 매칭되었습니다.",
            top_k=top_k,
        )

    return result


def triage(
    text: str,
    index: OntologyIndex,
    high: float = HIGH_THRESHOLD_DEFAULT,
    low: float = LOW_THRESHOLD_DEFAULT,
    name_searcher: Optional[Callable[[str], list[int]]] = None,
) -> TriageResult:
    """자유 입력 텍스트를 분류합니다.

    Parameters
    ----------
    text          : 사용자 자유 입력
    index         : startup 에 한 번 빌드한 OntologyIndex
    high          : in_scope 임계값 (default 0.70)
    low           : out_of_scope 임계값 (default 0.25)
    name_searcher : (선택) 제품명 LIKE 검색 콜백. 카테고리 / 도출 분류
                    매칭이 모두 실패한 뒤 호출되며, 적중하면 in_scope 으로
                    승급하고 ``matched_product_ids`` 를 채웁니다 (예: '그램 추천').
    """
    text = (text or "").strip()
    if not text:
        return TriageResult(
            decision="out_of_scope",
            user_message="입력이 비어 있습니다.",
            top_k=[],
        )

    q_emb = ollama_client.embed(text)
    top_k = index.search(q_emb, k=5)

    if not top_k:
        return TriageResult(
            decision="out_of_scope",
            user_message="ontology 인덱스가 비어 있습니다.",
            top_k=[],
        )

    # Pre-check: 인덱스 전체에서 카테고리 / 도출 분류 라벨 substring 검사.
    # 명시적인 카테고리 명사 (예: \"노트북\") 가 텍스트에 등장하면 임베딩
    # 점수 / LLM 판정과 무관하게 in_scope 으로 분류합니다 --- top-5 안에
    # 해당 라벨이 못 들어왔거나 LLM 이 페르소나 수식어 때문에 보수적으로
    # 답하는 경우를 결정적으로 막습니다.
    subject = index.find_subject_in_text(text)
    if subject is not None:
        return TriageResult(
            decision="in_scope",
            matched_iri=subject["iri"],
            related_class=subject["label"],
            user_message=f"'{subject['label']}' 와 매칭되었습니다.",
            top_k=top_k,
        )

    # Pre-check 2: 제품명 LIKE 검색 (브랜드 / 모델 토큰 매칭).
    # ontology 카테고리에 없는 고유명사 (예: "그램" → LG 그램) 를 처리합니다.
    # 카테고리 매칭이 우선이므로 ("노트북 추천" 은 위 단계에서 먼저 잡힘)
    # 이 단계는 정말로 카테고리에 없는 토큰만 도달합니다.
    if name_searcher is not None:
        try:
            name_ids = name_searcher(text)
        except Exception:
            name_ids = []
        if name_ids:
            return TriageResult(
                decision="in_scope",
                matched_iri=None,
                related_class=None,
                user_message=f"'{text}' 와 일치하는 제품 {len(name_ids)}건을 찾았습니다.",
                top_k=top_k,
                matched_product_ids=name_ids,
            )

    best = top_k[0]
    score = float(best["score"])
    best_kind = str(best.get("kind", ""))

    # 페르소나 단독 매칭은 자동 승인 금지 --- "개발자에게 맞는 햄버거" 처럼
    # 수식어만 ontology 안에 있고 주제 명사 (햄버거) 는 밖일 수 있어
    # LLM 의미 검증이 필요합니다.
    if score >= high and best_kind != "persona":
        candidate = TriageResult(
            decision="in_scope",
            matched_iri=best["iri"],
            related_class=best["label"],
            user_message=f"'{best['label']}' 와 매칭되었습니다.",
            top_k=top_k,
        )
        return _enforce_shopping_subject(candidate, text, top_k, index)

    if score < low:
        return TriageResult(
            decision="out_of_scope",
            matched_iri=None,
            related_class=None,
            user_message=(
                f"제가 아는 범위에는 '{text}' 이(가) 없어요. "
                "쇼핑 추천 관련 질문만 답변할 수 있습니다."
            ),
            top_k=top_k,
        )

    # 중간 영역: LLM 호출 + 주제어 substring 가드 후처리
    return _enforce_shopping_subject(llm_judge(text, top_k), text, top_k, index)
