"""키워드 자연어 -> IntentRequest 변환.

LLM 없이 사전 + 정규식만으로 \"학생용 100만원 미만 노트북\" 같은 자연어
질의를 구조화된 ``IntentRequest`` 로 변환합니다.

설계 의도:
    - 단순 사전 매핑으로 시작하고, 필요 시 항목을 추가합니다.
    - 자연어 표현이 다양해질수록 사전을 확장하면 됩니다.
    - LLM 호출 비용 없이 결정론적 변환이 가능합니다.
"""

from __future__ import annotations

import re

from .schemas import IntentRequest, QueryConstraints


# 키워드 -> 페르소나 매핑
#
# 매칭 순서가 곧 우선순위입니다 (먼저 hit 한 페르소나로 break).
# "추천" 같은 너무 광범위한 단어는 일부러 빼놓아야 합니다 --- 그렇지 않으면
# 모든 쇼핑 문장이 general 로 흡수되어 다른 페르소나가 사실상 동작하지
# 않습니다. 매칭이 하나도 안 되면 함수 끝에서 general 로 fallback 합니다.
_PERSONA_KEYWORDS: dict[str, list[str]] = {
    # \"새벽 (노트북)\" 키워드는 가장 좁고 명확한 의도이므로 가장 먼저 매칭합니다.
    # 다른 페르소나 키워드 (학생 / 전문가 등) 와 의미가 겹치지 않도록 \"새벽\" /
    # \"휴대용\" 등 휴대성 우선 표현만 등록합니다.
    "dawn": ["새벽 노트북", "새벽", "휴대용 노트북", "초경량 노트북"],
    "student": ["학생", "가성비", "대학생", "공부"],
    "professional": [
        "전문가", "고성능", "프로", "개발자", "엔지니어", "디자이너",
        "크리에이터", "작업용", "업무용", "코딩",
    ],
    "value_shopper": ["선물", "저예산", "알뜰", "예산", "저렴"],
    "general": ["일반"],
}

# 키워드 -> 카테고리 매핑
_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "노트북": ["노트북", "랩탑"],
    "태블릿": ["태블릿", "패드"],
    "데스크탑": ["데스크탑", "PC"],
    "전자제품": ["전자제품"],
}


def parse_query(text: str, explain: bool = False) -> IntentRequest:
    """자연어 텍스트를 ``IntentRequest`` 로 변환합니다.

    Parameters
    ----------
    text    : str    사용자 자연어 질의
    explain : bool   분류 근거 동봉 여부

    Returns
    -------
    IntentRequest    persona / constraints 가 채워진 구조화 요청
    """
    if not text:
        return IntentRequest(persona="general", explain=explain)

    persona: str | None = None
    for key, kws in _PERSONA_KEYWORDS.items():
        if any(kw in text for kw in kws):
            persona = key
            break
    if persona is None:
        persona = "general"

    category: str | None = None
    for cat, kws in _CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in kws):
            category = cat
            break

    max_price: float | None = None
    m = re.search(r"(\d+)\s*만원", text)
    if m:
        max_price = float(int(m.group(1)) * 10_000)

    constraints = None
    if category is not None or max_price is not None:
        constraints = QueryConstraints(category=category, max_price=max_price)

    return IntentRequest(
        persona=persona,
        constraints=constraints,
        query=text,
        explain=explain,
    )
