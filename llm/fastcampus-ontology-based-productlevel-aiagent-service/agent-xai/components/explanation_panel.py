"""XAI 패널 --- 6 개의 탭으로 단일 상품의 \"왜 / 어떻게\" 를 보여줍니다.

탭 구성
-------
1. 추론 요약 (high-level overview)
2. HighRated 근거 (트리거 리뷰 목록)
3. StudentFriendly 분해 (HighRated ∩ BudgetFriendly 체크리스트)
4. 페르소나 매칭 (페르소나 선택 시에만 노출)
5. 반사실 시뮬레이션 (가격 슬라이더 → /xai/explain 재호출)
6. 그래프 (streamlit-agraph 서브그래프)
"""

from __future__ import annotations

from typing import Any, Optional

import streamlit as st

from api_client import BackendError, BaseClient
from components.graph_view import render_graph


# recommend.PERSONA_MAP 키 -> 한국어 라벨 (페르소나 탭에서 사용자에게 보여줄 용)
_PERSONA_LABELS: dict[str, str] = {
    "student": "학생",
    "professional": "전문가",
    "value_shopper": "선물",
    "general": "일반",
}


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_explain(
    base_url: str,
    product_id: int,
    persona_key: Optional[str],
    counterfactual_price: Optional[int],
) -> dict[str, Any]:
    """``/xai/explain`` 호출 결과를 캐싱합니다 (슬라이더 tick 마다 재호출 방지)."""
    client = BaseClient(base_url=base_url)
    return client.explain(
        product_id,
        persona=persona_key,
        counterfactual_price=counterfactual_price,
    )


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_graph(base_url: str, product_id: int) -> dict[str, Any]:
    client = BaseClient(base_url=base_url)
    return client.explain_graph(product_id)


def render_xai_panel(
    client: BaseClient,
    product_id: int,
    persona_key: Optional[str],
    candidates: Optional[list[dict[str, Any]]] = None,
) -> None:
    """선택된 상품 한 건의 XAI 패널을 렌더링합니다.

    Parameters
    ----------
    client
        ``BaseClient`` 인스턴스 (기본 정보 호출용 --- 캐싱은 base_url 키로
        이루어지므로 두 번 만들 필요 없습니다).
    product_id
        선택된 상품 ID.
    persona_key
        ``recommend.PERSONA_MAP`` 키 (student / professional / value_shopper /
        general). 페르소나 탭에서 사용됩니다.
    candidates
        ``/recommend`` 가 돌려준 추천 후보 전체 목록. 그래프 탭의 trace\_path
        타깃 selectbox 에 사용됩니다 (현재 상품 제외). ``None`` 이면 trace\_path
        섹션이 숨겨집니다.
    """
    base_url = client.base_url

    # 1. 기본 explain 호출 (반사실 없음)
    try:
        body = _fetch_explain(base_url, product_id, persona_key, None)
    except BackendError as exc:
        st.error(f"XAI 호출 실패: {exc}")
        return

    name = body.get("name") or f"product/{product_id}"
    price = body.get("price")
    st.subheader(f"XAI: {name}")

    # 현재 페르소나를 명시하여 \"전문가 페르소나인데 왜 StudentFriendly 분해
    # 가 보이지?\" 같은 혼동을 줄입니다. 페르소나는 추천 후보를 좁히는
    # 필터일 뿐, /xai/explain 은 선택된 상품의 모든 도출 분류를 함께 진단
    # 합니다 (한 상품이 여러 분류를 동시에 만족할 수 있기 때문).
    persona_caption = (
        f"페르소나: {_PERSONA_LABELS.get(persona_key, persona_key)}"
        if persona_key
        else "페르소나: (자연어 모드)"
    )
    if price is not None:
        st.caption(f"{persona_caption} · 현재 가격: ₩{float(price):,.0f}")
    else:
        st.caption(persona_caption)

    # 탭 라벨은 좁은 컬럼에서도 한 줄에 다 보이도록 짧게 둡니다.
    (
        summary_tab,
        high_tab,
        student_tab,
        persona_tab,
        cf_tab,
        graph_tab,
        path_tab,
    ) = st.tabs(
        [
            "요약",
            "HighRated",
            "StudentFriendly",
            "페르소나",
            "반사실",
            "그래프",
            "경로",
        ]
    )

    # 추론 요약
    with summary_tab:
        _render_summary(body)

    # HighRated 근거
    with high_tab:
        _render_high_rated(body.get("high_rated"))

    # StudentFriendly 분해
    with student_tab:
        _render_student_friendly(body.get("student_friendly"))

    # 페르소나 매칭
    with persona_tab:
        _render_persona(body.get("persona_match"), persona_key)

    # 반사실 시뮬레이션
    with cf_tab:
        _render_counterfactual(base_url, product_id, persona_key, price)

    # 그래프 --- 1-hop 서브그래프 (단일 상품 시점)
    with graph_tab:
        try:
            graph_data = _fetch_graph(base_url, product_id)
        except BackendError as exc:
            st.error(f"그래프 호출 실패: {exc}")
        else:
            render_graph(graph_data)

    # 경로 --- 다른 상품과의 BFS 경로 (두 상품 시점)
    with path_tab:
        _render_trace_path_section(client, product_id, candidates or [])


# --------------------------- 그래프 탭 --- trace_path ---------------------------


# 경로에 등장하는 주요 술어의 의미 풀이.
# trace_path 결과에서 ``relatedTo`` 같은 도출 술어가 \"왜\" 발화했는지를
# 사용자가 한눈에 알 수 있도록 룰 본문 / 의미를 한 줄씩 보여줍니다.
_PREDICATE_MEANING: dict[str, str] = {
    "mall:relatedTo": (
        "두 상품이 **같은 카테고리** 에 속하고 한쪽이 **HighRated** 일 때 "
        "SWRL 룰 `SameCategoryAsHighRated` 가 발화하여 추가됩니다 — "
        "즉 \"같은 카테고리의 평점 좋은 상품\" 이라는 의미입니다."
    ),
    "mall:belongsToCategory": (
        "상품이 어떤 카테고리(노트북 / 태블릿 등)에 속하는지를 나타내는 "
        "기본 트리플입니다."
    ),
    "mall:hasReview": "상품에 달린 리뷰를 가리키는 트리플입니다.",
    "mall:hasRating": "리뷰의 별점 (1~5) 을 나타내는 트리플입니다.",
    "mall:hasName": "상품 이름을 담는 데이터 트리플입니다.",
    "mall:hasPrice": "상품 가격을 담는 데이터 트리플입니다.",
}


def _render_trace_path_section(
    client: BaseClient,
    source_pid: int,
    candidates: list[dict[str, Any]],
) -> None:
    """그래프 탭 하단의 trace_path 위젯.

    추천 후보 중 한 상품을 골라 ``현재 상품 ↔ 타깃 상품`` 사이의 BFS 경로를
    찾아 화살표 사슬로 보여줍니다. 같은 카테고리 / ``relatedTo`` 사슬을 통해
    \"왜 이 둘이 함께 추천됐는가\" 를 시각적으로 답합니다.
    """
    others = [
        c for c in candidates
        if int(c.get("product_id", -1)) != int(source_pid)
        and c.get("product_id") is not None
    ]
    if not others:
        return

    st.divider()
    st.markdown("**🔗 다른 상품과의 경로**")
    st.caption(
        "추천 후보 중 한 상품을 골라 현재 상품 사이의 그래프 경로를 BFS 로 "
        "찾습니다 (같은 카테고리 / relatedTo 사슬)."
    )

    label_to_pid: dict[str, int] = {
        f"{c.get('name', '?')}  (#{c.get('product_id')})": int(c["product_id"])
        for c in others
    }
    target_label = st.selectbox(
        "타깃 상품",
        list(label_to_pid.keys()),
        key=f"trace_target_{source_pid}",
    )
    max_depth = st.slider(
        "최대 탐색 깊이 (BFS 상한)",
        min_value=1,
        max_value=5,
        value=3,
        key=f"trace_depth_{source_pid}",
        help=(
            "BFS 가 탐색할 그래프 거리의 **상한**입니다. "
            "실제 경로는 이 범위 안에서 가장 짧은 것이 반환되므로, "
            "이미 1 단계 경로가 있으면 슬라이더를 키워도 결과가 동일하게 유지됩니다. "
            "값이 의미를 가지는 경우는 두 상품이 멀리 떨어져 있을 때 — "
            "이때 슬라이더가 작으면 '경로 없음', 키우면 비로소 경로가 발견됩니다."
        ),
    )

    if not st.button("경로 찾기", key=f"trace_btn_{source_pid}", type="primary"):
        return

    target_pid = label_to_pid[target_label]
    try:
        result = client.trace_path(
            a=f"product/{source_pid}",
            b=f"product/{target_pid}",
            max_depth=int(max_depth),
        )
    except BackendError as exc:
        st.error(f"경로 호출 실패: {exc}")
        return

    if not result.get("found"):
        st.info(
            f"max_depth ≤ {max_depth} 범위에서 경로를 찾지 못했습니다. "
            "슬라이더를 키워 다시 시도해 보시기 바랍니다."
        )
        return

    path = result.get("path") or []
    length = int(result.get("length") or 0)
    if length < max_depth:
        st.success(
            f"**{length} 단계 최단 경로**를 찾았습니다 "
            f"(max_depth {max_depth} 안 — 더 짧은 경로가 있어 슬라이더 값과 무관합니다)."
        )
    else:
        st.success(
            f"**{length} 단계 경로**를 찾았습니다 "
            f"(max_depth {max_depth} 의 한계까지 탐색)."
        )

    # 화살표 사슬 시각화 --- product/source → predicate → target → predicate → ...
    chain: list[str] = [f"**`product/{source_pid}`**"]
    seen_preds: list[str] = []
    for step in path:
        pred = step.get("predicate", "?")
        tgt = step.get("target", "?")
        direction = step.get("direction", "→")
        chain.append(f" {direction} `{pred}` {direction} **`{tgt}`**")
        if pred and pred not in seen_preds:
            seen_preds.append(pred)
    st.markdown("".join(chain))

    # 경로에 등장한 술어의 의미 풀이 --- "왜 relatedTo 인지" 사용자에게 알려줍니다.
    explained = [p for p in seen_preds if p in _PREDICATE_MEANING]
    if explained:
        st.markdown("**경로의 의미**")
        for pred in explained:
            st.markdown(f"💡 `{pred}` — {_PREDICATE_MEANING[pred]}")

    with st.expander("path 상세 (JSON)"):
        st.json(result)


# --------------------------- 탭별 렌더 ---------------------------


def _render_summary(body: dict[str, Any]) -> None:
    """탭 1 --- 결론을 한눈에 정리합니다."""
    high = body.get("high_rated") or {}
    student = body.get("student_friendly") or {}
    persona = body.get("persona_match")

    rows = [
        ("HighRated 충족", high.get("satisfied")),
        ("StudentFriendly 충족", student.get("satisfied")),
    ]
    if persona is not None:
        rows.append((f"페르소나 매칭 ({persona.get('label')})", persona.get("matched")))

    cols = st.columns(len(rows))
    for col, (label, ok) in zip(cols, rows):
        col.metric(label, "충족" if ok else "미충족")

    st.caption("자세한 근거는 옆의 다른 탭에서 확인하실 수 있습니다.")


def _render_high_rated(data: Optional[dict[str, Any]]) -> None:
    """탭 2 --- 트리거 리뷰 리스트."""
    if not data:
        st.caption("HighRated 데이터가 비어 있습니다.")
        return

    st.caption(
        "이 상품이 HighRated 룰 (평점 4점 이상 리뷰 존재) 을 만족하는지 "
        "보여주는 진단입니다. 페르소나와 무관한 도출 분류 룰입니다."
    )

    satisfied = data.get("satisfied")
    rule = data.get("rule") or ""
    st.markdown(f"**룰:** `{rule}`")
    st.markdown(
        f"**판정:** {'충족 ✅' if satisfied else '미충족 ❌'} · "
        f"DB 평균 평점 {data.get('db_avg_rating', '?')} · "
        f"리뷰 {data.get('db_review_count', 0)}건"
    )

    reviews = data.get("reviews") or []
    if not reviews:
        st.info("평점 4점 이상의 트리거 리뷰가 없습니다.")
        return

    for r in reviews:
        rid = r.get("review", "?")
        rating = r.get("rating", "?")
        comment = r.get("comment") or "(코멘트 없음)"
        with st.container(border=True):
            st.caption(f"{rid} · {rating}점")
            st.write(comment)


def _render_student_friendly(data: Optional[dict[str, Any]]) -> None:
    """탭 3 --- HighRated ∩ BudgetFriendly 체크리스트."""
    if not data:
        st.caption("StudentFriendly 데이터가 비어 있습니다.")
        return

    st.caption(
        "이 상품이 StudentFriendly 룰 (HighRated ∩ BudgetFriendly) 을 "
        "만족하는지 보여주는 진단입니다. 선택하신 페르소나와 무관하며, "
        "한 상품이 여러 도출 분류를 동시에 만족할 수 있습니다."
    )

    st.markdown(f"**룰:** `{data.get('rule', '')}`")
    st.markdown(f"**결론:** {data.get('conclusion', '')}")

    high = data.get("high_rated") or {}
    budget = data.get("budget_friendly") or {}

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**HighRated**")
        st.write(
            f"{'✅ 충족' if high.get('satisfied') else '❌ 미충족'} · "
            f"리뷰 {high.get('db_review_count', 0)}건"
        )
        st.caption(high.get("rule", ""))
    with col2:
        st.markdown("**BudgetFriendly**")
        price = budget.get("price")
        threshold = budget.get("threshold", 0)
        if price is not None:
            st.write(
                f"{'✅ 충족' if budget.get('satisfied') else '❌ 미충족'} · "
                f"₩{float(price):,.0f} ≤ ₩{float(threshold):,.0f}"
            )
        else:
            st.write("가격 정보 없음")
        st.caption(budget.get("rule", ""))


def _render_persona(
    data: Optional[dict[str, Any]], persona_key: Optional[str]
) -> None:
    """탭 4 --- 페르소나 체크리스트."""
    if persona_key is None:
        st.info("사이드바에서 페르소나를 선택하시면 매칭 근거가 표시됩니다.")
        return
    label = _PERSONA_LABELS.get(persona_key, persona_key)
    if data is None:
        st.info(
            f"선택하신 페르소나 (`{label}`) 는 XAI 페르소나 룰에 매핑되지 "
            "않아 체크리스트가 비어 있습니다."
        )
        return

    st.markdown(f"**페르소나:** {data.get('label', label)}")
    st.markdown(f"**결론:** {data.get('conclusion', '')}")

    for c in data.get("checks") or []:
        ok = c.get("ok")
        st.write(
            f"{'✅' if ok else '❌'} **{c.get('항목', '?')}** --- "
            f"{c.get('detail', '')}"
        )


def _render_counterfactual(
    base_url: str,
    product_id: int,
    persona_key: Optional[str],
    current_price: Optional[float],
) -> None:
    """탭 5 --- 가격 슬라이더로 반사실 분류 변화를 비교합니다."""
    if current_price is None:
        st.info("가격 정보가 없어 반사실 시뮬레이션을 수행할 수 없습니다.")
        return

    base_price = int(current_price)
    lo = max(0, int(base_price * 0.5))
    hi = max(lo + 1_000, int(base_price * 1.5))
    new_price = st.slider(
        "가상 가격",
        min_value=lo,
        max_value=hi,
        value=base_price,
        step=10_000,
        key=f"cf_slider_{product_id}",
    )

    try:
        body = _fetch_explain(base_url, product_id, persona_key, int(new_price))
    except BackendError as exc:
        st.error(f"반사실 호출 실패: {exc}")
        return

    cf = body.get("counterfactual")
    if not cf:
        st.caption("반사실 결과가 비어 있습니다.")
        return

    flipped = cf.get("flipped")
    delta = cf.get("delta_price")
    st.markdown(
        f"**가격 변화:** {('+' if (delta or 0) >= 0 else '')}₩"
        f"{float(delta or 0):,.0f} · "
        f"**StudentFriendly 분류 뒤집힘:** "
        f"{'예 ✅' if flipped else '아니오'}"
    )

    original = cf.get("original") or {}
    after = cf.get("counterfactual") or {}
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**원본**")
        st.write(_format_snapshot(original))
    with col2:
        st.markdown("**반사실**")
        st.write(_format_snapshot(after))


def _format_snapshot(snap: dict[str, Any]) -> dict[str, str]:
    price = snap.get("price")
    return {
        "가격": f"₩{float(price):,.0f}" if price is not None else "?",
        "HighRated": "✅" if snap.get("high_rated") else "❌",
        "BudgetFriendly": "✅" if snap.get("budget_friendly") else "❌",
        "StudentFriendly": "✅" if snap.get("student_friendly") else "❌",
    }
