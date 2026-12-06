"""
Tiny-Mall 작은 쇼핑몰 테마 설정 및 앱 구성

이 모듈은 Streamlit 애플리케이션의 전체 테마, 색상, 스타일을 정의합니다.
신선한 민트 테마는 높은 가독성과 현대적인 디자인을 제공합니다.
"""

# ============================================================================
# 테마 색상 정의 (신선한 민트 - 높은 가독성)
# ============================================================================

# 신선한 민트 색상 팔레트
# 밝은 민트 배경에 진한 민트 텍스트로 탁월한 가독성을 제공하는 색상 구성
THEME = {
    "bg": "#f0f9f8",  # 배경색: 매우 밝은 민트 (전체 앱 배경)
    "card_bg": "#e0f2f1",  # 카드 배경색: 밝은 민트 (상품 카드, 메트릭 카드)
    "primary_accent": "#00695c",  # 강조색: 진한 청록 (버튼, 가격, 링크)
    "text": "#1a3a37",  # 기본 텍스트 색상: 진한 민트 (높은 대비, 우수한 가독성)
    "white": "#ffffff",  # 흰색: 제목, 중요 텍스트
}

# ============================================================================
# 앱 기본 설정
# ============================================================================

APP_NAME = "작은 쇼핑몰"  # 앱의 이름
APP_ICON = "🛍️"  # 앱의 아이콘 (이모지)
PAGE_TITLE = f"{APP_ICON} {APP_NAME}"  # 페이지 타이틀 (탭에 표시)
DB_PATH = "db/tiny_mall.db"  # SQLite 데이터베이스 파일 경로

# ============================================================================
# 커스텀 CSS 스타일시트
# ============================================================================

# 신선한 민트 테마의 커스텀 CSS
# Streamlit 애플리케이션 전체의 시각적 스타일을 정의합니다
CUSTOM_CSS = f"""
<style>
    /* 전체 앱 배경색 및 텍스트 색상 설정 */
    /* 어두운 배경에 밝은 텍스트로 눈에 편안한 디자인 구현 */
    .stApp {{
        background-color: {THEME["bg"]};
        color: {THEME["text"]};
    }}

    /* 사이드바 스타일: 메인 배경과 다른 색으로 구분 */
    [data-testid="stSidebar"] {{
        background-color: {THEME["card_bg"]};
    }}

    /* 상품 카드 기본 스타일 */
    /* 상품 목록에서 각 상품을 표시하는 카드의 모양 정의 */
    .product-card {{
        background-color: {THEME["card_bg"]};  /* 카드 배경색 */
        border-radius: 12px;  /* 둥근 모서리 */
        padding: 1.2rem;  /* 내부 여백 */
        margin-bottom: 1rem;  /* 아래쪽 여백 */
        border: 1px solid rgba(112, 169, 161, 0.2);  /* 은은한 경계선 */
        transition: transform 0.2s ease, box-shadow 0.2s ease;  /* 부드러운 애니메이션 */
    }}
    /* 상품 카드 호버 효과: 마우스를 올려놓으면 시각적 피드백 제공 */
    .product-card:hover {{
        transform: translateY(-2px);  /* 위로 2px 올라가는 효과 */
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);  /* 그림자 추가 */
    }}

    /* 가격 텍스트 스타일 */
    /* 강조색으로 눈에 띄게 표시하여 사용자 시선 유도 */
    .price-text {{
        color: {THEME["primary_accent"]};
        font-size: 1.3rem;
        font-weight: 700;
    }}

    /* 별점 표시 스타일 */
    /* 리뷰의 별점을 황금색으로 표시 */
    .star-rating {{
        color: #ff9800;  /* 주황색 별 아이콘 (높은 가시성) */
        font-size: 1.1rem;
    }}

    /* 버튼 기본 스타일 */
    /* 주요 액션(클릭) 버튼의 스타일 정의 */
    .stButton > button {{
        background-color: {THEME["primary_accent"]};  /* 강조색 배경: 깊은 청록 */
        color: {THEME["white"]};  /* 흰색 텍스트 */
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
    }}
    /* 버튼 호버 효과: 마우스를 올려놓으면 색상 변경 */
    .stButton > button:hover {{
        background-color: #004d40;  /* 더 진한 청록색 */
    }}

    /* 카테고리 태그 스타일 */
    /* 카테고리 정보를 작은 태그 형태로 표시 */
    .category-tag {{
        display: inline-block;
        background-color: rgba(112, 169, 161, 0.15);  /* 반투명한 강조색 배경 */
        color: {THEME["primary_accent"]};
        padding: 0.25rem 0.75rem;
        border-radius: 20px;  /* 캡슐/알약 모양 */
        font-size: 0.85rem;
        margin-right: 0.4rem;
    }}

    /* SNS 링크 스타일 */
    /* SNS 프로필/채널 링크를 표시하는 스타일 */
    .sns-link {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.3rem 0.8rem;
        border-radius: 6px;
        background-color: rgba(112, 169, 161, 0.1);  /* 매우 옅은 강조색 배경 */
        color: {THEME["primary_accent"]};
        text-decoration: none;
        font-size: 0.9rem;
        margin-right: 0.5rem;
    }}

    /* 모든 제목(h1, h2, h3) 스타일 */
    /* 제목들을 진한 청록색으로 표시하여 시각적 강조 */
    h1, h2, h3 {{
        color: {THEME["primary_accent"]} !important;
    }}

    /* 메트릭 카드 스타일 */
    /* 숫자 통계(예: 총 상품 수)를 표시하는 카드 */
    [data-testid="stMetric"] {{
        background-color: {THEME["card_bg"]};
        border-radius: 10px;
        padding: 1rem;
        border: 1px solid rgba(112, 169, 161, 0.15);
    }}
</style>
"""

# ============================================================================
# SNS 플랫폼 아이콘 매핑
# ============================================================================

# 각 SNS 플랫폼에 해당하는 이모지 아이콘
# 상품 상세 페이지에서 SNS 링크를 표시할 때 사용
# 플랫폼명을 키로 하고 시각적으로 구분되는 이모지를 값으로 사용
SNS_ICONS = {
    "instagram": "📸",  # 인스타그램: 카메라
    "tiktok": "🎵",  # 틱톡: 음악 음표
    "youtube": "🎬",  # 유튜브: 영화 클래퍼
    "twitter": "🐦",  # 트위터/X: 새
    "facebook": "📘",  # 페이스북: 파란 책
    "blog": "📝",  # 블로그: 메모장
}

# ============================================================================
# 주문 상태 라벨 및 이모지
# ============================================================================

# 주문의 다양한 상태를 사용자 친화적인 한글 라벨로 표시
# 주문 관리 페이지에서 주문 상태를 직관적으로 나타냅니다
# 상태 코드를 키로 하고 이모지 + 한글 라벨을 값으로 사용
ORDER_STATUS = {
    "pending": "⏳ 처리중",  # 처리 중: 시래계 이모지로 시간 경과를 시각화
    "completed": "✅ 완료",  # 완료됨: 체크마크로 완료 상태 표시
    "cancelled": "❌ 취소됨",  # 취소됨: X 표시로 취소 상태 표시
}
