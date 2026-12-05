"""14개 쇼핑 추천 SWRL 규칙 — 자유롭게 수정해 보세요.

각 규칙은 dict 로 표현되며, 학습자는 `swrl` 필드의 문자열만 바꿔도
새로운 판단 로직을 만들 수 있습니다. 규칙 카테고리는 슬라이드의
4가지 패턴(분류 / 검증 / 필터링 / 추천 / 관계도출)에 대응됩니다.
"""

from __future__ import annotations

# 추론기 실행 전에 onto 안에 미리 만들어 둘 사용자 개체 이름들.
USER_INDIVIDUALS = [
    "GeneralUser",
    "StudentUser",
    "ProfessionalUser",
    "ValueShopper",
    "CasualUser",
]


RULES: list[dict] = [
    # ---------------- 분류 (Classification) ----------------
    {
        "name": "HighRated",
        "category": "분류",
        "description": "리뷰 평점이 4점 이상인 상품을 고평가 상품으로 분류",
        "swrl": (
            "Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s) "
            "^ greaterThanOrEqual(?s, 4) "
            "-> HighRated(?p)"
        ),
    },
    {
        "name": "LowRated",
        "category": "분류",
        "description": "리뷰 평점이 2점 이하인 상품을 저평가 상품으로 분류",
        "swrl": (
            "Product(?p) ^ hasReview(?p, ?r) ^ hasRating(?r, ?s) "
            "^ lessThanOrEqual(?s, 2) "
            "-> LowRated(?p)"
        ),
    },
    {
        "name": "BudgetFriendly",
        "category": "분류",
        "description": "가격 100만원 이하 상품 (가성비 후보)",
        "swrl": (
            "Product(?p) ^ hasPrice(?p, ?price) "
            "^ lessThanOrEqual(?price, 1000000) "
            "-> BudgetFriendly(?p)"
        ),
    },
    {
        "name": "PremiumProduct",
        "category": "분류",
        "description": "가격 200만원 이상의 프리미엄 상품",
        "swrl": (
            "Product(?p) ^ hasPrice(?p, ?price) "
            "^ greaterThanOrEqual(?price, 2000000) "
            "-> PremiumProduct(?p)"
        ),
    },
    {
        "name": "MidRange",
        "category": "분류",
        "description": "가격이 100만원 초과 200만원 미만인 중간 가격대 상품",
        "swrl": (
            "Product(?p) ^ hasPrice(?p, ?price) "
            "^ greaterThan(?price, 1000000) "
            "^ lessThan(?price, 2000000) "
            "-> MidRange(?p)"
        ),
    },

    # ---------------- 검증 (Validation) ----------------
    {
        "name": "PriceAnomaly",
        "category": "검증",
        "description": "가격이 1,000원 이하로 등록된 데이터 품질 이상치 감지",
        "swrl": (
            "Product(?p) ^ hasPrice(?p, ?price) "
            "^ lessThanOrEqual(?price, 1000) "
            "-> PriceAnomaly(?p)"
        ),
    },
    {
        "name": "SuspiciousReviewProduct",
        "category": "검증",
        "description": "5점 리뷰와 1점 리뷰가 동시에 달려 있는 의심 상품",
        # owlready2 의 SWRL 에는 깔끔한 differentFrom 빌트인이 없어
        # 두 개의 hasReview / hasRating 원자에 각각 비교 builtin 을 거는 패턴을 사용.
        "swrl": (
            "Product(?p) "
            "^ hasReview(?p, ?r1) ^ hasRating(?r1, ?s1) "
            "^ greaterThanOrEqual(?s1, 5) "
            "^ hasReview(?p, ?r2) ^ hasRating(?r2, ?s2) "
            "^ lessThanOrEqual(?s2, 1) "
            "-> SuspiciousReviewProduct(?p)"
        ),
    },

    # ---------------- 필터링 (Composition) ----------------
    {
        "name": "StudentFriendly",
        "category": "필터링",
        "description": "BudgetFriendly + HighRated 를 동시에 만족 (학생용 가성비)",
        "swrl": (
            "BudgetFriendly(?p) ^ HighRated(?p) "
            "-> StudentFriendly(?p)"
        ),
    },
    {
        "name": "Professional",
        "category": "필터링",
        "description": "PremiumProduct + HighRated (전문가용 고성능)",
        "swrl": (
            "PremiumProduct(?p) ^ HighRated(?p) "
            "-> Professional(?p)"
        ),
    },
    {
        "name": "WorthChecking",
        "category": "필터링",
        "description": "MidRange + HighRated (한 번 살펴볼 만한 상품)",
        "swrl": (
            "MidRange(?p) ^ HighRated(?p) "
            "-> WorthChecking(?p)"
        ),
    },

    # ---------------- 추천 (Recommendation) ----------------
    {
        "name": "RecommendToAll",
        "category": "추천",
        "description": "고평가 상품은 모든 일반 사용자에게 추천",
        "swrl": (
            "HighRated(?p) "
            "-> recommendedFor(?p, GeneralUser)"
        ),
    },
    {
        "name": "RecommendForStudent",
        "category": "추천",
        "description": "StudentFriendly 상품은 학생 사용자에게 추천",
        "swrl": (
            "StudentFriendly(?p) "
            "-> recommendedFor(?p, StudentUser)"
        ),
    },
    {
        "name": "RecommendForProfessional",
        "category": "추천",
        "description": "Professional 상품은 전문가 사용자에게 추천",
        "swrl": (
            "Professional(?p) "
            "-> recommendedFor(?p, ProfessionalUser)"
        ),
    },

    # ---------------- 관계 도출 (Graph Edge) ----------------
    {
        "name": "SameCategoryAsHighRated",
        "category": "관계도출",
        "description": "고평가 상품과 같은 카테고리의 다른 상품에 relatedTo 엣지 추가",
        "swrl": (
            "HighRated(?p1) ^ belongsToCategory(?p1, ?c) "
            "^ Product(?p2) ^ belongsToCategory(?p2, ?c) "
            "-> relatedTo(?p2, ?p1)"
        ),
    },
]


# 카테고리별로 미리 그룹화 — 노트북 표시용
RULES_BY_CATEGORY: dict[str, list[dict]] = {}
for _r in RULES:
    RULES_BY_CATEGORY.setdefault(_r["category"], []).append(_r)


def print_rule(name: str) -> None:
    """규칙을 보기 좋게 출력한다."""
    for r in RULES:
        if r["name"] == name:
            print(f"[{r['category']}] {r['name']}")
            print(f"  설명: {r['description']}")
            print(f"  SWRL:")
            for line in _wrap_swrl(r["swrl"]):
                print(f"    {line}")
            return
    print(f"⚠️  '{name}' 규칙을 찾지 못했습니다.")


def _wrap_swrl(swrl: str) -> list[str]:
    """SWRL 문자열을 head/body 경계와 ^ 단위로 보기 쉽게 줄바꿈한다."""
    if "->" in swrl:
        body, head = swrl.split("->", 1)
        body_lines = [a.strip() for a in body.split("^") if a.strip()]
        out = [body_lines[0]]
        for atom in body_lines[1:]:
            out.append(f"^ {atom}")
        out.append(f"-> {head.strip()}")
        return out
    return [swrl]
