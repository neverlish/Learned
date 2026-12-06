"""agent-xai 의 입력 변환 / API 클라이언트 / XAI 패널 모듈 단위 테스트.

streamlit AppTest 까지 가지 않고도 핵심 함수의 import / 시그니처를 검증합니다.
"""

from __future__ import annotations

import os
import sys


# agent-xai 패키지 root 를 sys.path 에 추가 (pytest 가 어디서 호출되어도 import 가능)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import importlib  # noqa: E402


def test_app_module_imports() -> None:
    """app.py 가 syntax error 없이 import 가능."""
    mod = importlib.import_module("app")
    assert hasattr(mod, "build_payload")
    assert hasattr(mod, "main")


def test_build_payload_structured() -> None:
    """자유 입력이 비어 있으면 구조화 payload (agent-ui 와 동일 거동)."""
    from app import build_payload

    payload = build_payload(
        {
            "persona": "student",
            "category": "노트북",
            "max_price": 1_000_000,
            "free_text": "",
            "explain": True,
            "submitted": True,
        }
    )
    assert payload["persona"] == "student"
    assert payload["constraints"]["category"] == "노트북"
    assert payload["constraints"]["max_price"] == 1_000_000
    assert payload["explain"] is True
    assert "query" not in payload


def test_api_client_has_xai_methods() -> None:
    """BaseClient 에 explain / explain_graph / trace_path 가 노출됩니다."""
    mod = importlib.import_module("api_client")
    assert hasattr(mod, "BaseClient")
    assert hasattr(mod, "BackendError")
    assert callable(getattr(mod.BaseClient, "explain", None))
    assert callable(getattr(mod.BaseClient, "explain_graph", None))
    assert callable(getattr(mod.BaseClient, "trace_path", None))


def test_explanation_panel_imports() -> None:
    """``render_xai_panel`` 함수가 노출됩니다."""
    mod = importlib.import_module("components.explanation_panel")
    assert callable(getattr(mod, "render_xai_panel", None))


def test_graph_view_imports() -> None:
    """``render_graph`` 함수가 노출됩니다."""
    mod = importlib.import_module("components.graph_view")
    assert callable(getattr(mod, "render_graph", None))
