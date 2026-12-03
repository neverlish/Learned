"""
Tiny-Mall: 작은 쇼핑몰 - 메인 홈페이지

이 파일은 Streamlit 쇼핑몰 애플리케이션의 메인 진입점입니다.
신선한 민트 테마를 적용하고, 카테고리 개요와 추천 상품을 보여줍니다.

실행 방법:
    streamlit run app.py
"""
import streamlit as st
import sys
import os

# 프로젝트 루트를 Python 경로에 추가하여 utils 패키지를 import 할 수 있게 함
sys.path.insert(0, os.path.dirname(__file__))

# 설정값 import: 페이지 제목, 앱 아이콘/이름, 테마 색상, 커스텀 CSS
from utils.config import PAGE_TITLE, APP_ICON, APP_NAME, THEME, CUSTOM_CSS
# 데이터베이스 함수: 세션 생성, 상품/카테고리 조회
from utils.database import get_session, get_products, get_categories

# 홈페이지에 표시할 추천 상품의 최대 개수
FEATURED_COUNT = 6


def main():
    """
    메인 함수: Streamlit 페이지 구성

    페이지 구성 요소:
    1. 헤더 - 쇼핑몰 이름과 설명
    2. 카테고리 태그 - 등록된 모든 카테고리를 태그 형태로 표시
    3. 추천 상품 - 최신 상품 6개를 카드 레이아웃으로 표시
    4. 쇼핑몰 통계 - 총 상품 수와 카테고리 수를 메트릭으로 표시
    5. 사이드바 - 앱 이름과 저작권 정보
    """
    # Streamlit 페이지 기본 설정 (제목, 아이콘, 와이드 레이아웃)
    st.set_page_config(page_title=PAGE_TITLE, page_icon=APP_ICON, layout="wide")

    # 신선한 민트 테마 CSS 적용 (배경색, 카드 스타일, 버튼 등)
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    # ── 헤더 섹션 ──────────────────────────────────────────────
    # 쇼핑몰 이름을 중앙 정렬로 표시
    st.markdown(
        f"<h1 style='text-align:center; color:{THEME['white']};'>"
        f"{APP_ICON} {APP_NAME}</h1>",
        unsafe_allow_html=True,
    )
    # 부제목: 쇼핑몰 설명 (primary_accent 색상 적용)
    st.markdown(
        f"<p style='text-align:center; color:{THEME['primary_accent']};'>"
        "신선한 민트 테마 기반 학습용 쇼핑몰 데모</p>",
        unsafe_allow_html=True,
    )

    st.divider()

    # ── 데이터베이스 세션 ──────────────────────────────────────
    # 세션을 열고, 작업 완료 후 반드시 닫아야 함 (finally 블록에서 처리)
    session = get_session()
    try:
        # 모든 카테고리와 상품을 데이터베이스에서 조회
        categories = get_categories(session)
        products = get_products(session)

        # ── 카테고리 개요 섹션 ────────────────────────────────
        # 등록된 카테고리가 있을 경우, category-tag 스타일의 태그로 표시
        if categories:
            st.subheader("📂 카테고리")
            badges = "".join(
                f"<span class='category-tag'>{cat.name}</span>" for cat in categories
            )
            st.markdown(badges, unsafe_allow_html=True)
            st.write("")  # 카테고리와 추천 상품 사이 여백

        # ── 추천 상품 섹션 ────────────────────────────────────
        # 최신 상품 중 FEATURED_COUNT(6)개를 3열 그리드로 표시
        st.subheader("⭐ 추천 상품")
        featured = products[:FEATURED_COUNT] if products else []

        if not featured:
            # 상품이 없을 때 안내 메시지 표시
            st.info("등록된 상품이 없습니다. 관리 페이지에서 상품을 추가해 주세요.")
        else:
            # 3열 컬럼 생성 (상품 수가 3개 미만이면 그 수만큼만)
            cols = st.columns(min(len(featured), 3))
            for i, product in enumerate(featured):
                # i % 3 으로 각 상품을 순환하며 컬럼에 배치
                with cols[i % 3]:
                    # product-card 클래스: 호버 시 그림자 효과가 있는 카드 스타일
                    st.markdown("<div class='product-card'>", unsafe_allow_html=True)

                    # 상품 이미지가 있으면 표시
                    if product.image_url:
                        st.image(product.image_url, use_container_width=True)

                    # 상품명 (볼드 처리)
                    st.markdown(f"**{product.name}**")

                    # 가격 표시 (price-text 클래스: primary_accent 색상, 볼드)
                    st.markdown(
                        f"<span class='price-text'>₩{product.price:,.0f}</span>",
                        unsafe_allow_html=True,
                    )

                    # 상품 설명 (80자까지만 표시, 초과 시 '...' 추가)
                    if product.description:
                        st.caption(
                            product.description[:80]
                            + ("..." if len(product.description) > 80 else "")
                        )

                    st.markdown("</div>", unsafe_allow_html=True)

        # ── 쇼핑몰 통계 섹션 ─────────────────────────────────
        # st.metric 으로 총 상품 수와 카테고리 수를 시각적으로 표시
        st.divider()
        st.subheader("📊 쇼핑몰 현황")
        c1, c2 = st.columns(2)
        c1.metric("총 상품 수", len(products) if products else 0)
        c2.metric("카테고리 수", len(categories) if categories else 0)

    finally:
        # 데이터베이스 세션을 반드시 닫아 리소스 누수 방지
        session.close()

    # ── 사이드바 ──────────────────────────────────────────────
    # 앱 이름과 저작권 정보를 사이드바에 표시
    with st.sidebar:
        st.markdown(f"### {APP_ICON} {APP_NAME}")
        st.markdown("---")
        st.caption("© 2024 작은 쇼핑몰")


# 스크립트가 직접 실행될 때 main() 호출
if __name__ == "__main__":
    main()
