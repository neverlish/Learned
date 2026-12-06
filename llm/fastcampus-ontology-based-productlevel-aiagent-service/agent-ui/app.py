"""Streamlit 쇼핑 에이전트 UI --- agent-backend 호출 + Triage 그라데이션.

실행
----
.. code-block:: bash

    cd agent-ui
    pip install -r requirements.txt
    streamlit run app.py

전제 조건
---------
- agent-backend 가 ``http://localhost:8000`` 에서 동작 중 (uvicorn).
- (선택) Ollama 모델이 받아져 있어야 자유 입력 Triage 가 실제로 분기합니다.
  테스트 / 데모 목적이라면 ``OLLAMA_MOCK=1`` 으로 백엔드를 실행하세요.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from api_client import BackendError, BaseClient
from components.cards import (
    render_explanation,
    render_product_card,
    render_triage,
)


st.set_page_config(page_title="쇼핑 에이전트", layout="wide")


@st.cache_resource(show_spinner=False)
def get_client() -> BaseClient:
    """페이지 전체에서 재사용되는 backend 클라이언트."""
    return BaseClient()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_structure() -> dict[str, Any]:
    return get_client().get_ontology_structure()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_price_range() -> dict[str, Any]:
    return get_client().get_price_range()


# --------------------------- 사이드바 (입력 폼) ---------------------------


def render_sidebar() -> dict[str, Any]:
    """ontology 메타데이터로 폼 위젯을 동적으로 채웁니다."""
    st.sidebar.header("쇼핑 의도 입력")

    try:
        structure = fetch_structure()
        price_range = fetch_price_range()
    except BackendError as exc:
        st.sidebar.error(f"백엔드 연결 실패: {exc}")
        st.stop()

    personas: dict[str, dict] = structure.get("personas", {})
    persona_keys = list(personas.keys()) or ["general"]

    persona = st.sidebar.selectbox(
        "페르소나",
        options=persona_keys,
        format_func=lambda k: personas.get(k, {}).get("label", k),
    )

    categories: list[str] = structure.get("categories", []) or []
    category_options = ["(선택 안 함)"] + sorted(categories)
    category = st.sidebar.selectbox("카테고리", options=category_options)
    category_value = None if category == "(선택 안 함)" else category

    lo = float(price_range.get("min", 0.0))
    hi = float(price_range.get("max", 5_000_000.0))
    if hi <= lo:
        hi = lo + 1.0
    default_max = min(hi, 1_000_000.0)
    if default_max < lo:
        default_max = hi
    max_price = st.sidebar.slider(
        "최대 가격",
        min_value=int(lo),
        max_value=int(hi),
        value=int(default_max),
        step=10_000,
    )

    free_text = st.sidebar.text_input("또는 자연어로 입력", "")

    explain = st.sidebar.toggle("왜 추천했는지 보기", value=False)

    submitted = st.sidebar.button("추천 받기", type="primary", use_container_width=True)

    return {
        "persona": persona,
        "category": category_value,
        "max_price": max_price,
        "free_text": free_text.strip(),
        "explain": explain,
        "submitted": submitted,
    }


# --------------------------- 메인 (호출 + 디스플레이) ---------------------------


def build_payload(form: dict[str, Any]) -> dict[str, Any]:
    """사이드바 폼 입력을 ``/recommend`` payload 로 변환합니다.

    자유 입력이 있으면 Triage 흐름 (query 만 보냄), 없으면 구조화 흐름.
    """
    if form["free_text"]:
        return {
            "query": form["free_text"],
            "explain": form["explain"],
        }
    return {
        "persona": form["persona"],
        "constraints": {
            "max_price": float(form["max_price"]),
            "category": form["category"],
        },
        "explain": form["explain"],
    }


def render_results(resp: dict[str, Any]) -> None:
    """추천 응답 + Triage 분기를 한 화면에 그립니다."""
    triage = resp.get("triage")
    suppress_items = render_triage(triage)

    items = resp.get("items") or []
    if suppress_items:
        # related / out_of_scope 인 경우 카드 그리드는 생략
        return

    if not items:
        st.info("조건에 맞는 추천 결과가 없습니다.")
        return

    st.subheader(f"추천 상품 ({len(items)}건)")
    cols = st.columns(2)
    for i, item in enumerate(items):
        with cols[i % 2]:
            render_product_card(item)


def main() -> None:
    st.title("온톨로지 기반 쇼핑 에이전트")
    st.caption(
        "왼쪽 사이드바의 폼이 ontology 가 정의한 가용 영역을 노출합니다. "
        "자유 입력은 백엔드 Triage 가 의미 판단합니다."
    )

    form = render_sidebar()
    if not form["submitted"]:
        st.info("왼쪽에서 페르소나 / 카테고리 / 가격을 고른 뒤 [추천 받기] 를 누르세요.")
        return

    payload = build_payload(form)

    try:
        resp = get_client().recommend(payload)
    except BackendError as exc:
        st.error(f"백엔드 호출 실패: {exc}")
        return

    render_results(resp)

    if form["explain"]:
        st.divider()
        st.subheader("왜 추천했는가")
        render_explanation(resp.get("explanation"))


if __name__ == "__main__":
    main()
