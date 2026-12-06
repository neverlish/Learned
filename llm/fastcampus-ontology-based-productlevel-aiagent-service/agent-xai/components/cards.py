"""Streamlit 카드 / 설명 / Triage 렌더 컴포넌트.

설계 의도
---------
- ``app.py`` 가 호출하기 쉽도록 단일 책임 함수만 노출합니다.
- 모든 함수는 ``st.*`` 호출 외 부수효과가 없습니다 --- 테스트가 쉽습니다.
"""

from __future__ import annotations

from typing import Any

import streamlit as st


PLACEHOLDER_IMAGE = "https://placehold.co/240x180?text=No+Image"


# 도출 분류 라벨별 뱃지 색상.
# 데이터 이상치(빨강) / 부정 평가(빨강) / 페르소나 적합(초록) / 가격대(파랑·보라) 로 구분합니다.
_BADGE_COLOR: dict[str, str] = {
    "PriceAnomaly": "red",
    "SuspiciousReviewProduct": "red",
    "LowRated": "red",
    "HighRated": "green",
    "StudentFriendly": "green",
    "Professional": "green",
    "WorthChecking": "green",
    "BestDeal": "green",
    "BudgetFriendly": "blue",
    "MidRange": "blue",
    "PremiumProduct": "violet",
}


def _render_classification_badges(classifications: list[str]) -> str | None:
    """``classifications`` 리스트를 Streamlit colored-badge 마크다운으로 변환합니다."""
    if not classifications:
        return None
    parts = [
        f":{_BADGE_COLOR.get(c, 'gray')}-badge[{c}]" for c in classifications
    ]
    return " ".join(parts)


def render_product_card(item: dict[str, Any]) -> None:
    """단일 상품 카드 한 장."""
    with st.container(border=True):
        col1, col2 = st.columns([1, 3])
        col1.image(item.get("image_url") or PLACEHOLDER_IMAGE)
        col2.write(f"**{item.get('name', '이름 없음')}**")
        price = item.get("price")
        if price is not None:
            col2.write(f"₩{float(price):,.0f}")
        badges = _render_classification_badges(item.get("classifications") or [])
        if badges:
            col2.markdown(badges)
        col2.caption(f"카테고리: {item.get('category', '미분류')}")
        rating = item.get("rating_avg")
        if rating is not None:
            col2.metric(
                label="평균 평점",
                value=f"{float(rating):.2f}",
                delta=f"{int(item.get('n_reviews') or 0)} 리뷰",
            )


def render_explanation(explanation: dict[str, Any] | None) -> None:
    """``explain=True`` 일 때 한 페이지에 모든 evidence 를 펼칩니다."""
    if not explanation:
        st.caption("백엔드 응답에 근거가 동봉되지 않았습니다 (스코프 밖 또는 후보 없음).")
        return

    matched = explanation.get("matched_persona", "?")
    with st.expander(f"매칭 페르소나: **{matched}**", expanded=True):
        evidence_map: dict[str, dict] = explanation.get("evidence", {}) or {}
        if not evidence_map:
            st.caption("evidence 가 비어 있습니다.")
            return
        for pid, ev in evidence_map.items():
            st.write(f"**상품 {pid}**")
            rules = ev.get("rules_fired") or []
            if rules:
                st.caption("발화 룰: " + ", ".join(rules))
            price_check = ev.get("price_check")
            if price_check:
                st.caption(price_check)
            for r in ev.get("review_evidence") or []:
                rid = r.get("review_id", "?")
                rating = r.get("rating", "?")
                comment = r.get("comment") or ""
                st.caption(f"리뷰 {rid} · {rating}점 · {comment}")
            st.divider()


def render_triage(triage: dict[str, Any] | None) -> bool:
    """Triage 결과를 그라데이션 메시지로 렌더링합니다.

    Returns
    -------
    bool   ``True`` 인 경우 추천 결과 카드를 \"표시하지 말 것\" (in_scope 가 아님).
    """
    if not triage:
        return False

    decision = triage.get("decision")
    msg = triage.get("user_message") or ""

    if decision == "in_scope":
        st.success(msg or "ontology 안의 질문으로 판단되어 추천을 진행합니다.")
        return False

    if decision == "related":
        st.info(msg or "정확한 항목은 없지만 인접 카테고리를 안내합니다.")
        related = triage.get("related_class")
        if related:
            st.caption(f"인접 클래스: **{related}**")
        return True

    # out_of_scope
    st.warning(msg or "쇼핑 추천 범위 밖의 질문입니다.")
    top_k = triage.get("top_k") or []
    if top_k:
        with st.expander("그래도 가까웠던 항목 보기"):
            for k in top_k[:3]:
                st.caption(
                    f"{k.get('label')} ({k.get('kind')}) · "
                    f"score={float(k.get('score', 0.0)):.3f}"
                )
    return True
