"""agent-ui 의 입력 변환 / Triage 그라데이션 처리 단위 테스트.

streamlit AppTest 까지 가지 않고도 ``build_payload`` /
``components.cards`` 의 핵심 분기 로직을 검증합니다.
"""

from __future__ import annotations

import os
import sys

# agent-ui 패키지 root 를 sys.path 에 추가 (pytest 가 어디서 호출되어도 import 가능)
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
    """자유 입력이 비어 있으면 구조화 payload."""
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


def test_build_payload_natural_language() -> None:
    """자유 입력이 있으면 query 만 보냄 (Triage 흐름)."""
    from app import build_payload

    payload = build_payload(
        {
            "persona": "general",
            "category": None,
            "max_price": 500_000,
            "free_text": "햄버거 가격",
            "explain": False,
            "submitted": True,
        }
    )
    assert payload["query"] == "햄버거 가격"
    assert "persona" not in payload
    assert "constraints" not in payload


def test_api_client_module_imports() -> None:
    """api_client 가 import 가능 + BaseClient 시그니처 보존."""
    mod = importlib.import_module("api_client")
    assert hasattr(mod, "BaseClient")
    assert hasattr(mod, "BackendError")
