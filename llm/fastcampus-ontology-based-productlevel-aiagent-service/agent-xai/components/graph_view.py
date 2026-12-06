"""streamlit-agraph 래퍼 --- 백엔드 JSON 을 노드 / 간선 시각화로 변환합니다.

설계 의도
---------
- 백엔드는 ``{"nodes": [...], "edges": [...]}`` 형태의 dict 를 줍니다.
- 본 모듈은 그것을 ``streamlit_agraph.Node`` / ``Edge`` 객체로 매핑하고
  ``agraph(...)`` 호출 한 줄로 그립니다.
- 노드 종류별 크기는 product 가 가장 크고, class > review/category 순입니다.
- 색상은 백엔드가 이미 지정한 값을 그대로 사용합니다.
- 초기 배치는 product 가 중심에 오는 라디얼 좌표를 명시해 화면 가운데로 정렬합니다.
"""

from __future__ import annotations

import math
from typing import Any

import streamlit as st


# 종류별 노드 크기 (가독성 우선)
_NODE_SIZE: dict[str, int] = {
    "product": 30,
    "class": 22,
    "review": 18,
    "category": 18,
    "other": 16,
}


def _compute_radial_positions(
    nodes_data: list[dict[str, Any]],
    canvas_width: float = 720.0,
    canvas_height: float = 520.0,
    radius: float = 200.0,
) -> dict[str, tuple[float, float]]:
    """1-hop 서브그래프를 라디얼 배치 — product 가 캔버스 중앙, 나머지가 둘레 원.

    vis-network 의 기본 카메라는 logical (0, 0) 을 캔버스 좌상단에 매핑하고
    stabilization fit 가 자동으로 트리거되지 않는 케이스가 있습니다. 그래서
    좌표 자체를 *캔버스 픽셀 중심* (canvas_width/2, canvas_height/2) 기준으로
    옮겨 놓아 fit 없이도 화면 가운데로 정렬되게 합니다.
    """
    if not nodes_data:
        return {}

    cx, cy = canvas_width / 2.0, canvas_height / 2.0

    products = [n for n in nodes_data if n.get("kind") == "product"]
    others = [n for n in nodes_data if n.get("kind") != "product"]

    positions: dict[str, tuple[float, float]] = {}
    for n in products:
        positions[str(n["id"])] = (cx, cy)

    n_others = max(len(others), 1)
    for j, n in enumerate(others):
        angle = 2 * math.pi * j / n_others - math.pi / 2  # 12 시 방향부터
        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)
        positions[str(n["id"])] = (x, y)

    return positions


def render_graph(graph_data: dict[str, Any]) -> None:
    """``{"nodes": [...], "edges": [...]}`` 를 streamlit-agraph 로 그립니다.

    streamlit-agraph 가 설치되어 있지 않거나 import 에 실패하면 안내 캡션을
    노출하고 데이터 표만 보여줍니다 (실습 환경에서 패키지 충돌이 있을 수
    있으므로 fallback 을 둡니다).
    """
    nodes_data = graph_data.get("nodes") or []
    edges_data = graph_data.get("edges") or []

    if not nodes_data:
        st.info("그래프에 표시할 노드가 없습니다.")
        return

    try:
        from streamlit_agraph import Config, Edge, Node, agraph
    except Exception as exc:  # pragma: no cover  # 패키지 미설치 fallback
        st.warning(
            "streamlit-agraph 패키지를 불러오지 못했습니다. "
            "표 뷰로 대체합니다."
        )
        st.caption(f"세부: {exc}")
        st.write({"nodes": nodes_data, "edges": edges_data})
        return

    positions = _compute_radial_positions(nodes_data, canvas_width=720, canvas_height=520)
    nodes = [
        Node(
            id=str(n["id"]),
            label=str(n.get("label") or n["id"]),
            size=_NODE_SIZE.get(n.get("kind", "other"), _NODE_SIZE["other"]),
            color=str(n.get("color") or "#868E96"),
            # 캔버스 픽셀 중심 기준 라디얼 좌표로 고정 — fit-to-view 에 의존하지 않습니다.
            x=positions.get(str(n["id"]), (360.0, 260.0))[0],
            y=positions.get(str(n["id"]), (360.0, 260.0))[1],
            fixed={"x": True, "y": True},
        )
        for n in nodes_data
    ]
    edges = [
        Edge(
            source=str(e["source"]),
            target=str(e["target"]),
            label=str(e.get("label") or ""),
        )
        for e in edges_data
    ]

    # 노드 좌표가 캔버스 픽셀 중심 기준으로 미리 계산돼 있고 fixed=True 라
    # 화면 정중앙에 정착합니다. 사용자는 드래그 / 줌으로 자유롭게 재배치 가능.
    config = Config(
        width=720,
        height=520,
        directed=True,
        physics=False,
        hierarchical=False,
        nodeHighlightBehavior=True,
        highlightColor="#FFD43B",
    )
    agraph(nodes=nodes, edges=edges, config=config)

    st.caption(
        "색상 안내: "
        ":red[●] 상품 · :blue[●] 리뷰 · :green[●] 카테고리 · "
        ":violet[●] 분류 클래스 · :gray[●] 기타"
    )
