"""DawnFriendly --- '새벽 노트북' 도출 분류 (Enhanced 전용).

명명 컨벤션
-----------
``BudgetFriendly`` / ``StudentFriendly`` 와 동일한 *Friendly 패턴으로 두어
다른 도출 분류와 동일한 SPARQL · whitelist · evidence 인프라를 그대로
재사용합니다. 클래스 IRI 는 ``mall:DawnFriendly``, 사용자 노출 라벨은
\"새벽 노트북\" 입니다.

정의
----
\"새벽 노트북\" = 가볍고(저중량), 작고(컴팩트한 화면), 배터리가 오래가며,
휴대성이 좋은 노트북 / 태블릿. 이른 새벽에 들고 나가 카페 · 출퇴근길 ·
외근에서 콘센트 없이 한참 쓸 수 있는 휴대용 머신을 의미합니다.

데이터 한계
-----------
``abox_inferred.ttl`` 의 ``mall:hasWeight``, ``mall:hasScreenSize``,
``mall:hasBattery`` 는 모두 자유 문자열입니다 (예: \"약 1.41kg\",
\"15.6인치 (39.6cm)\", \"43Wh\", \"10.9小时\"). SPARQL 만으로는 깔끔하게
필터할 수 없으므로 정규식 기반 파서로 숫자를 뽑아 점수화합니다.

분류 규칙
---------
1. mall:belongsToCategory ∈ { 노트북, 태블릿 }
2. weight  ≤ 1.5 kg                (가벼움)
3. screen  ≤ 14.0 인치              (작음 / 컴팩트)
4. battery ≥ 8 시간 또는 ≥ 50 Wh   (긴 배터리)

\"카테고리 충족\" + \"2 / 3 / 4 중 2 가지 이상 충족\" → ``mall:DawnFriendly``.
2 가지 이상 기준으로 한 이유: 무게 / 화면 / 배터리 중 한 항목이 \"미확인\"
으로 비어 있어도 다른 두 항목으로 휴대성을 판단할 수 있도록 하기 위함.

Materialization
---------------
``materialize_dawn_friendly(g)`` 는 그래프에 ``rdf:type mall:DawnFriendly``
트리플을 삽입합니다. lifespan startup 에 한 번 호출되며, 이후 SPARQL
추천은 다른 도출 분류 (HighRated / BudgetFriendly 등) 와 동일한 패턴으로
``?p a mall:DawnFriendly`` 필터를 사용할 수 있습니다.
"""

from __future__ import annotations

import re
from typing import Optional

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"
MALL = Namespace(MALL_IRI)


DAWN_CATEGORIES: tuple[str, ...] = ("노트북", "태블릿")
WEIGHT_KG_LIMIT = 1.5
SCREEN_INCHES_LIMIT = 14.0
BATTERY_HOURS_LIMIT = 8.0
BATTERY_WH_LIMIT = 50.0
MIN_SCORE = 2  # 무게 / 화면 / 배터리 중 2 가지 이상


# 데이터 예시:
#   "약 1.41kg" / "1.49kg" / "약 2.3kg"   -> kg
#   "466g (Wi-Fi 모델)" / "293g (17.39oz)" -> g
_WEIGHT_KG_RE = re.compile(r"(\d+(?:\.\d+)?)\s*kg", re.IGNORECASE)
_WEIGHT_G_RE = re.compile(r"(\d+(?:\.\d+)?)\s*g\b", re.IGNORECASE)

# "11인치" / "15.6인치 (39.6cm)" / "11.0英寸" / "10.95인치"
_SCREEN_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:인치|英寸|inch|in\b)", re.IGNORECASE)

# "10.9小时" / "최대 15시간 사용 가능"
_BATTERY_HOUR_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:시간|小时|hour|hr)", re.IGNORECASE)
# "43Wh" / "70Wh"
_BATTERY_WH_RE = re.compile(r"(\d+(?:\.\d+)?)\s*Wh", re.IGNORECASE)


# --------------------------- 파서 ---------------------------


def parse_weight_kg(s: Optional[str]) -> Optional[float]:
    """무게 문자열에서 kg 단위 숫자를 뽑습니다 (없거나 \"미확인\" 이면 None)."""
    if not s or "미확인" in s:
        return None
    m = _WEIGHT_KG_RE.search(s)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    m = _WEIGHT_G_RE.search(s)
    if m:
        try:
            return float(m.group(1)) / 1000.0
        except ValueError:
            return None
    return None


def parse_screen_inches(s: Optional[str]) -> Optional[float]:
    if not s or "미확인" in s:
        return None
    m = _SCREEN_RE.search(s)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def parse_battery(
    s: Optional[str],
) -> tuple[Optional[float], Optional[float]]:
    """``(hours, watt_hours)`` 튜플. 둘 중 하나만 잡혀도 OK."""
    if not s or "미확인" in s:
        return None, None
    hours: Optional[float] = None
    wh: Optional[float] = None
    m = _BATTERY_HOUR_RE.search(s)
    if m:
        try:
            hours = float(m.group(1))
        except ValueError:
            pass
    m = _BATTERY_WH_RE.search(s)
    if m:
        try:
            wh = float(m.group(1))
        except ValueError:
            pass
    return hours, wh


# --------------------------- 스코어링 ---------------------------


def score_dawn_friendly(
    weight_kg: Optional[float],
    screen_inches: Optional[float],
    battery_hours: Optional[float],
    battery_wh: Optional[float],
) -> tuple[int, list[dict]]:
    """무게 / 화면 / 배터리 3 항목 중 충족한 개수와 체크리스트를 반환합니다."""
    checks: list[dict] = []
    score = 0

    if weight_kg is not None and weight_kg <= WEIGHT_KG_LIMIT:
        score += 1
        checks.append(
            {"항목": "가벼움", "ok": True,
             "detail": f"{weight_kg:.2f}kg ≤ {WEIGHT_KG_LIMIT}kg"}
        )
    else:
        checks.append(
            {"항목": "가벼움", "ok": False,
             "detail": f"{weight_kg:.2f}kg" if weight_kg is not None else "무게 미확인"}
        )

    if screen_inches is not None and screen_inches <= SCREEN_INCHES_LIMIT:
        score += 1
        checks.append(
            {"항목": "작음 (컴팩트)", "ok": True,
             "detail": f"{screen_inches}인치 ≤ {SCREEN_INCHES_LIMIT}인치"}
        )
    else:
        checks.append(
            {"항목": "작음 (컴팩트)", "ok": False,
             "detail": f"{screen_inches}인치" if screen_inches is not None else "화면 미확인"}
        )

    battery_ok = (
        (battery_hours is not None and battery_hours >= BATTERY_HOURS_LIMIT)
        or (battery_wh is not None and battery_wh >= BATTERY_WH_LIMIT)
    )
    if battery_ok:
        score += 1
        if battery_hours is not None and battery_hours >= BATTERY_HOURS_LIMIT:
            detail = f"{battery_hours}시간 ≥ {BATTERY_HOURS_LIMIT}시간"
        else:
            detail = f"{battery_wh}Wh ≥ {BATTERY_WH_LIMIT}Wh"
        checks.append({"항목": "긴 배터리", "ok": True, "detail": detail})
    else:
        if battery_hours is not None:
            detail = f"{battery_hours}시간 (< {BATTERY_HOURS_LIMIT}시간)"
        elif battery_wh is not None:
            detail = f"{battery_wh}Wh (< {BATTERY_WH_LIMIT}Wh)"
        else:
            detail = "배터리 정보 부족"
        checks.append({"항목": "긴 배터리", "ok": False, "detail": detail})

    return score, checks


# --------------------------- 머터리얼라이즈 ---------------------------


def materialize_dawn_friendly(g: Graph) -> int:
    """노트북 / 태블릿 카테고리 중 DawnFriendly 조건 충족 상품을 그래프에 박습니다.

    Returns
    -------
    int   추가된 ``rdf:type mall:DawnFriendly`` 트리플 수
    """
    sparql = f"""
    PREFIX mall: <{MALL_IRI}>
    SELECT ?p ?weight ?screen ?battery ?cname WHERE {{
      ?p mall:belongsToCategory ?cat .
      ?cat mall:hasCategoryName ?cname .
      OPTIONAL {{ ?p mall:hasWeight ?weight }}
      OPTIONAL {{ ?p mall:hasScreenSize ?screen }}
      OPTIONAL {{ ?p mall:hasBattery ?battery }}
    }}
    """
    n_added = 0
    seen: set = set()
    for row in g.query(sparql):
        cname = str(row["cname"]) if row["cname"] is not None else ""
        if cname not in DAWN_CATEGORIES:
            continue
        p = row["p"]
        if p in seen:
            continue
        seen.add(p)

        weight = parse_weight_kg(
            str(row["weight"]) if row["weight"] is not None else None
        )
        screen = parse_screen_inches(
            str(row["screen"]) if row["screen"] is not None else None
        )
        b_hours, b_wh = parse_battery(
            str(row["battery"]) if row["battery"] is not None else None
        )

        score, _ = score_dawn_friendly(weight, screen, b_hours, b_wh)
        if score >= MIN_SCORE:
            g.add((URIRef(str(p)), RDF.type, MALL.DawnFriendly))
            n_added += 1
    return n_added


# --------------------------- XAI 보조 ---------------------------


def explain_dawn_friendly(g: Graph, p_id: int) -> dict:
    """단일 상품에 대한 DawnFriendly 충족 근거 (XAI · /xai/explain 보조용)."""
    p_iri = URIRef(f"{MALL_IRI}product/{p_id}")
    weight_lit = g.value(p_iri, MALL.hasWeight)
    screen_lit = g.value(p_iri, MALL.hasScreenSize)
    battery_lit = g.value(p_iri, MALL.hasBattery)
    cat_iri = g.value(p_iri, MALL.belongsToCategory)
    cname = (
        str(g.value(cat_iri, MALL.hasCategoryName))
        if cat_iri is not None
        else None
    )

    weight = parse_weight_kg(str(weight_lit) if weight_lit is not None else None)
    screen = parse_screen_inches(str(screen_lit) if screen_lit is not None else None)
    b_hours, b_wh = parse_battery(
        str(battery_lit) if battery_lit is not None else None
    )
    score, checks = score_dawn_friendly(weight, screen, b_hours, b_wh)

    cat_ok = cname in DAWN_CATEGORIES
    cat_check = {
        "항목": "노트북 / 태블릿 카테고리",
        "ok": cat_ok,
        "detail": f"카테고리={cname}" if cname else "카테고리 정보 없음",
    }

    satisfied = cat_ok and score >= MIN_SCORE
    return {
        "satisfied": satisfied,
        "rule": (
            "DawnFriendly ← (노트북 ∪ 태블릿) ∧ "
            "(가벼움 + 작음 + 긴 배터리 중 2개 이상)"
        ),
        "category_check": cat_check,
        "checks": checks,
        "score": score,
        "min_score": MIN_SCORE,
        "raw": {
            "weight_kg": weight,
            "screen_inches": screen,
            "battery_hours": b_hours,
            "battery_wh": b_wh,
        },
        "conclusion": (
            "DawnFriendly 충족 (휴대성 우수)"
            if satisfied
            else "DawnFriendly 미충족"
        ),
    }
