"""Streamlit 쇼핑 에이전트 UI (XAI 버전).

agent-ui 의 카드 그리드를 그대로 둔 채, 오른쪽 컬럼에 XAI 패널을 붙여
선택한 상품의 추론 근거 / 페르소나 매칭 / 반사실 시뮬레이션 / 서브그래프를
한 화면에서 함께 보여드립니다.

실행
----
.. code-block:: bash

    cd agent-xai
    pip install -r requirements.txt
    streamlit run app.py

전제 조건
---------
- agent-backend 가 ``http://localhost:8000`` 에서 동작 중 (uvicorn).
- (선택) Ollama 가 받아져 있어야 자유 입력 Triage 가 실제로 분기합니다.
  테스트 / 데모 목적이라면 ``OLLAMA_MOCK=1`` 으로 백엔드를 실행하시기 바랍니다.
"""

from __future__ import annotations

from typing import Any, Optional

import streamlit as st

from api_client import BackendError, BaseClient
from components.cards import (
    render_explanation,
    render_product_card,
    render_triage,
)
from components.explanation_panel import render_xai_panel


st.set_page_config(page_title="쇼핑 에이전트 · XAI", layout="wide")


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
    """ontology 메타데이터로 폼 위젯을 동적으로 채웁니다.

    입력 방식 (구조화 폼 / 자연어 한 줄) 을 라디오로 먼저 고른 뒤 해당
    위젯만 노출하여 두 입력 경로가 섞이지 않도록 합니다.
    """
    st.sidebar.header("쇼핑 의도 입력")

    try:
        structure = fetch_structure()
        price_range = fetch_price_range()
    except BackendError as exc:
        st.sidebar.error(f"백엔드 연결 실패: {exc}")
        st.stop()

    mode = st.sidebar.radio(
        "입력 방식",
        options=["structured", "natural"],
        format_func=lambda k: (
            "구조화 폼 (페르소나 · 카테고리 · 가격)"
            if k == "structured"
            else "자연어 한 줄 (Triage 가 의미 판별)"
        ),
        index=0,
    )
    st.sidebar.divider()

    personas: dict[str, dict] = structure.get("personas", {})
    persona_keys = list(personas.keys()) or ["general"]

    categories: list[str] = structure.get("categories", []) or []
    category_options = ["(선택 안 함)"] + sorted(categories)

    lo = float(price_range.get("min", 0.0))
    hi = float(price_range.get("max", 5_000_000.0))
    if hi <= lo:
        hi = lo + 1.0
    default_max = min(hi, 1_000_000.0)
    if default_max < lo:
        default_max = hi

    # 모드와 무관하게 항상 정의되는 기본값 (반대 모드의 폼 키는 백엔드로
    # 보내지 않으므로 build_payload 가 알아서 무시합니다).
    persona = persona_keys[0]
    category_value: Optional[str] = None
    max_price = int(default_max)
    free_text = ""

    if mode == "structured":
        persona = st.sidebar.selectbox(
            "페르소나",
            options=persona_keys,
            format_func=lambda k: personas.get(k, {}).get("label", k),
        )
        category = st.sidebar.selectbox("카테고리", options=category_options)
        category_value = None if category == "(선택 안 함)" else category
        max_price = st.sidebar.slider(
            "최대 가격",
            min_value=int(lo),
            max_value=int(hi),
            value=int(default_max),
            step=10_000,
        )
    else:
        free_text = st.sidebar.text_input(
            "쇼핑 질문",
            value="",
            placeholder="예: 개발자에게 맞는 노트북 추천",
        )
        st.sidebar.caption(
            "Triage 가 ontology 안의 질문인지 먼저 판단합니다. "
            "범위 밖이면 부드럽게 거절합니다."
        )

    st.sidebar.divider()
    explain = st.sidebar.toggle("왜 추천했는지 보기", value=False)
    submitted = st.sidebar.button("추천 받기", type="primary", use_container_width=True)

    return {
        "mode": mode,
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

    ``mode`` 필드가 어느 흐름인지 명시합니다. 구버전 폼 (mode 키 없이
    free_text 비어있는지로만 판별) 도 호환되도록 fallback 합니다.
    """
    mode = form.get("mode")
    if mode is None:
        mode = "natural" if form.get("free_text") else "structured"

    if mode == "natural":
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


def render_cards(items: list[dict[str, Any]]) -> Optional[int]:
    """추천 카드를 그리고, 사용자가 선택한 product_id 를 반환합니다."""
    if not items:
        st.info("조건에 맞는 추천 결과가 없습니다.")
        return None

    st.subheader(f"추천 상품 ({len(items)}건)")
    # 좌측 컬럼이 페이지의 절반이라 카드는 1 열로 두어 가독성을 확보합니다.
    for item in items:
        render_product_card(item)

    options = [int(it.get("product_id")) for it in items if it.get("product_id") is not None]
    if not options:
        return None

    name_by_id = {
        int(it["product_id"]): str(it.get("name") or it["product_id"])
        for it in items
        if it.get("product_id") is not None
    }
    chosen = st.radio(
        "XAI 로 분석할 상품을 고르시기 바랍니다",
        options=options,
        format_func=lambda pid: f"{pid} · {name_by_id.get(pid, '?')}",
        horizontal=True,
        key="xai_product_choice",
    )
    return int(chosen) if chosen is not None else None


def main() -> None:
    st.title("온톨로지 기반 쇼핑 에이전트 · XAI")
    st.caption(
        "왼쪽에는 추천 카드, 오른쪽에는 선택 상품의 XAI 패널이 표시됩니다. "
        "탭으로 HighRated 근거 / StudentFriendly 분해 / 페르소나 / 반사실 / "
        "그래프를 차례로 살펴볼 수 있습니다."
    )

    form = render_sidebar()

    # [추천 받기] 클릭은 그 한 번의 rerun 동안만 True 이므로, 응답을
    # session_state 에 보관하여 이후 radio / 슬라이더 rerun 에서도 재사용합니다.
    if form["submitted"]:
        payload = build_payload(form)
        try:
            resp = get_client().recommend(payload)
        except BackendError as exc:
            st.error(f"백엔드 호출 실패: {exc}")
            return
        st.session_state["xai_resp"] = resp
        st.session_state["xai_form"] = form

    resp = st.session_state.get("xai_resp")
    cached_form = st.session_state.get("xai_form")
    if resp is None or cached_form is None:
        st.info("왼쪽에서 페르소나 / 카테고리 / 가격을 고른 뒤 [추천 받기] 를 누르시기 바랍니다.")
        return

    triage = resp.get("triage")
    suppress_items = render_triage(triage)
    items = resp.get("items") or []
    if suppress_items:
        return

    # 카드 → 구분선 → XAI 패널 순으로 스택. 좌우 분할 시 우측 컬럼 폭이
    # 좁아 탭 6 개의 일부가 가려지는 현상을 막기 위해 패널이 페이지 전체
    # 폭을 쓰도록 둡니다.
    selected_pid = render_cards(items)

    st.divider()
    if selected_pid is None:
        st.info("위에서 상품을 하나 고르시면 XAI 패널이 활성화됩니다.")
    else:
        persona_for_xai = (
            None if cached_form["free_text"] else cached_form.get("persona")
        )
        render_xai_panel(
            get_client(),
            selected_pid,
            persona_for_xai,
            candidates=items,
        )

    if cached_form["explain"]:
        st.divider()
        st.subheader("왜 추천했는가")
        render_explanation(resp.get("explanation"))


if __name__ == "__main__":
    main()
