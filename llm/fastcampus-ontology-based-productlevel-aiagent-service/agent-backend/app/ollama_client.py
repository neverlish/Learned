"""Ollama 클라이언트 래퍼 --- embed + chat_json 두 함수.

설계 의도
---------
- ``OLLAMA_HOST`` 환경변수로 호스트 변경 가능 (default localhost:11434).
- ``OLLAMA_MOCK=1`` 일 때 외부 호출 없이 결정론적 dummy 응답을 돌려
  자동 테스트 / CI 환경에서도 동일한 코드 경로가 동작합니다.
- 모킹 응답은 hash 기반 결정론적 벡터 + 키워드 휴리스틱 JSON 으로
  실제 모델 의존 없이 triage 분기를 검증할 수 있게 만듭니다.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from typing import Any

EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
CHAT_MODEL = os.environ.get("OLLAMA_CHAT_MODEL", "qwen2.5:7b")
EMBED_DIM = 64  # mock 전용 임베딩 차원


def _is_mock() -> bool:
    return os.environ.get("OLLAMA_MOCK", "").lower() in {"1", "true", "yes"}


def _mock_embed(text: str) -> list[float]:
    """결정론적 mock 임베딩.

    동일 키워드를 공유하는 텍스트끼리는 cosine 유사도가 높아지도록
    word hash 합을 정규화하여 벡터를 생성합니다.
    """
    text = (text or "").strip().lower()
    vec = [0.0] * EMBED_DIM
    if not text:
        return vec
    # 단어 단위 + 한글 음절 단위 둘 다 가산
    tokens = text.split() + list(text)
    for tok in tokens:
        h = hashlib.sha256(tok.encode("utf-8")).digest()
        for i in range(EMBED_DIM):
            vec[i] += (h[i % len(h)] - 128) / 128.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _mock_chat_json(system: str, user: str) -> dict[str, Any]:
    """결정론적 mock LLM 응답.

    triage 의 "중간 영역" (related) 분기 시연이 가능하도록 사용자
    텍스트의 키워드를 기준으로 decision 을 분기합니다.
    """
    text = (user or "").lower()
    if any(k in text for k in ["햄버거", "라면", "음식", "food", "김치"]):
        return {
            "decision": "related",
            "related_class": "Food",
            "user_message": (
                "Food 카테고리는 있지만 해당 상품은 등록되어 있지 않습니다."
            ),
        }
    if any(k in text for k in ["노트북", "랩탑", "laptop", "전자제품"]):
        return {
            "decision": "in_scope",
            "related_class": "Electronics",
            "user_message": "추천 가능합니다.",
        }
    return {
        "decision": "out_of_scope",
        "related_class": None,
        "user_message": "쇼핑 추천만 답변할 수 있습니다.",
    }


def embed(text: str) -> list[float]:
    """단일 텍스트의 임베딩 벡터를 반환합니다."""
    if _is_mock():
        return _mock_embed(text)

    import ollama  # 지연 import --- 모킹 환경에서는 의존성 없음

    client = ollama.Client(
        host=os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    )
    resp = client.embeddings(model=EMBED_MODEL, prompt=text)
    return list(resp["embedding"])


def chat_json(system: str, user: str) -> dict[str, Any]:
    """system + user 메시지로 JSON 응답을 받습니다."""
    if _is_mock():
        return _mock_chat_json(system, user)

    import ollama

    client = ollama.Client(
        host=os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    )
    resp = client.chat(
        model=CHAT_MODEL,
        format="json",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    content = resp["message"]["content"]
    try:
        return json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return {
            "decision": "out_of_scope",
            "related_class": None,
            "user_message": "응답을 해석할 수 없어 거절합니다.",
        }
