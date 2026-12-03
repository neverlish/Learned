"""
상품 목록 페이지

전체 상품을 3열 카드 그리드로 표시합니다.
사이드바에서 검색, 카테고리 필터, 정렬 기능을 제공합니다.
각 상품 카드에서 '상세 보기' 버튼으로 상세 페이지로 이동합니다.
"""
import streamlit as st
import sys
import os

# 부모 디렉토리를 경로에 추가하여 utils 패키지를 import 할 수 있게 함
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# 신선한 민트 테마 테마 색상과 CSS
from utils.config import THEME, CUSTOM_CSS
# 데이터베이스 조회 함수들
from utils.database import (
    get_session,
    get_products,           # 전체 상품 목록 조회
    get_categories,         # 전체 카테고리 목록 조회
    get_products_by_category,  # 특정 카테고리의 상품 필터링
    search_products,        # 상품명 검색 (LIKE 쿼리)
)

# ── 페이지 설정 ──────────────────────────────────────────────
st.set_page_config(page_title="상품 목록 - Tiny-Mall", page_icon="📦", layout="wide")
# 신선한 민트 테마 테마 CSS 적용
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.title("📦 상품 목록")

# 데이터베이스 세션 생성 (finally에서 반드시 닫음)
session = get_session()
try:
    # 카테고리 목록 조회 (필터 드롭다운에 사용)
    categories = get_categories(session)

    # ── 사이드바: 검색 및 필터 ────────────────────────────────
    with st.sidebar:
        st.subheader("🔍 필터")

        # 텍스트 검색: 상품명에 대해 ILIKE 검색 수행
        search_query = st.text_input("상품 검색", placeholder="상품명을 입력하세요")

        # 카테고리 필터: "전체" + 각 카테고리명으로 드롭다운 구성
        category_names = ["전체"] + [cat.name for cat in categories]
        selected_category = st.selectbox("카테고리", category_names)

        # 정렬 옵션: 최신순(기본), 가격 낮은순, 가격 높은순
        sort_option = st.selectbox("정렬", ["최신순", "가격 낮은순", "가격 높은순"])

    # ── 상품 조회 (검색/필터 조건에 따라) ─────────────────────
    if search_query:
        # 검색어가 있으면 상품명으로 검색
        products = search_products(session, search_query)
        st.caption(f"'{search_query}' 검색 결과: {len(products)}건")
    elif selected_category != "전체":
        # 특정 카테고리가 선택되면 해당 카테고리의 상품만 조회
        cat = next((c for c in categories if c.name == selected_category), None)
        products = get_products_by_category(session, cat.id) if cat else []
        st.caption(f"카테고리: {selected_category} ({len(products)}건)")
    else:
        # 필터 없이 전체 상품 조회
        products = get_products(session)
        st.caption(f"전체 상품: {len(products)}건")

    # ── 정렬 처리 ─────────────────────────────────────────────
    if sort_option == "가격 낮은순":
        products = sorted(products, key=lambda p: p.price)
    elif sort_option == "가격 높은순":
        products = sorted(products, key=lambda p: p.price, reverse=True)
    else:
        # 최신순: created_at 기준 내림차순 (값이 없으면 빈 문자열로 대체)
        products = sorted(products, key=lambda p: p.created_at or "", reverse=True)

    # ── 상품 카드 그리드 (3열 레이아웃) ───────────────────────
    if not products:
        st.info("조건에 맞는 상품이 없습니다.")
    else:
        # 3개씩 묶어서 한 행에 표시
        for row_start in range(0, len(products), 3):
            row_products = products[row_start : row_start + 3]
            cols = st.columns(3)
            for i, product in enumerate(row_products):
                with cols[i]:
                    # product-card: 호버 시 그림자 효과가 있는 카드 컨테이너
                    st.markdown("<div class='product-card'>", unsafe_allow_html=True)

                    # 상품 이미지 표시 (이미지 URL이 있을 때만)
                    if product.image_url:
                        st.image(product.image_url, use_container_width=True)

                    # 상품명 (마크다운 볼드)
                    st.markdown(f"**{product.name}**")

                    # 가격 (price-text 클래스: primary_accent 색상)
                    st.markdown(
                        f"<span class='price-text'>₩{product.price:,.0f}</span>",
                        unsafe_allow_html=True,
                    )

                    # 상품 설명 미리보기 (100자까지)
                    if product.description:
                        st.caption(
                            product.description[:100]
                            + ("..." if len(product.description) > 100 else "")
                        )

                    # 평균 별점 표시 (리뷰가 있을 때만)
                    # product.reviews는 SQLAlchemy relationship으로 자동 로드됨
                    if product.reviews:
                        avg = sum(r.rating for r in product.reviews) / len(
                            product.reviews
                        )
                        stars = "⭐" * int(round(avg))
                        st.markdown(
                            f"<span class='star-rating'>{stars} ({avg:.1f})</span>",
                            unsafe_allow_html=True,
                        )

                    # '상세 보기' 버튼: 클릭 시 session_state에 상품 ID 저장 후 상세 페이지로 이동
                    if st.button("상세 보기", key=f"detail_{product.id}"):
                        st.session_state["selected_product_id"] = product.id
                        st.switch_page("pages/02_product_detail.py")

                    st.markdown("</div>", unsafe_allow_html=True)

finally:
    # 데이터베이스 세션 닫기
    session.close()
