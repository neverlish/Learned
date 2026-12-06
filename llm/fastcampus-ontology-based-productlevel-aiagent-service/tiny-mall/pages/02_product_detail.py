"""
상품 상세 페이지

선택한 상품의 상세 정보를 표시합니다.
- 상품 이미지, 이름, 가격, 설명
- 카테고리 태그
- SNS 링크 (Instagram, TikTok, YouTube 등)
- 리뷰 목록 (별점 + 코멘트)
- 새 리뷰 작성 폼
"""
import streamlit as st
import sys
import os

# 부모 디렉토리를 경로에 추가하여 utils 패키지를 import 할 수 있게 함
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# 테마 색상, CSS, SNS 아이콘 매핑 (config.py에서 정의)
from utils.config import THEME, CUSTOM_CSS, SNS_ICONS
# 데이터베이스 CRUD 함수들
from utils.database import (
    get_session,
    get_product_by_id,            # ID로 상품 조회
    get_products,                  # 모든 상품 목록 ("전체" 선택 시)
    get_categories,                # 모든 카테고리 목록 (사이드바 선택용)
    get_products_by_category,      # 특정 카테고리의 상품 목록
    get_reviews_by_product,        # 특정 상품의 리뷰 목록
    get_social_links_by_product,   # 특정 상품의 SNS 링크 목록
    get_attributes_by_product,     # 특정 상품의 속성 목록
    add_review,                    # 새 리뷰 저장
)

# ── 페이지 설정 ──────────────────────────────────────────────
st.set_page_config(page_title="상품 상세 - Tiny-Mall", page_icon="🔍", layout="wide")
# 신선한 민트 테마 테마 CSS 적용
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# 데이터베이스 세션 생성
session = get_session()
try:
    # session_state에서 이전 페이지에서 선택한 상품 ID를 가져옴
    # (01_products.py에서 '상세 보기' 버튼 클릭 시 저장됨)
    product_id = st.session_state.get("selected_product_id")

    # ── 사이드바: 카테고리 선택 드롭다운 ──────────────────────
    # 사이드바에서 카테고리를 선택하면 해당 카테고리의 첫 번째 상품을 자동 선택
    with st.sidebar:
        st.subheader("📂 카테고리 선택")
        categories = get_categories(session)

        if categories:
            # 카테고리 옵션 딕셔너리 생성 (전체 옵션 포함)
            category_options = {"전체": None}  # "전체"는 None으로 매핑
            for cat in categories:
                category_options[cat.name] = cat.id

            # 이전에 선택한 카테고리가 있으면 기본값으로 설정 (없으면 "전체")
            default_category = st.session_state.get("selected_category", "전체")

            # 카테고리 선택 드롭다운
            selected_category_name = st.selectbox(
                "카테고리를 선택하세요",
                list(category_options.keys()),
                index=list(category_options.keys()).index(default_category) if default_category in category_options else 0,
            )
            selected_category_id = category_options[selected_category_name]
            st.session_state["selected_category"] = selected_category_name
            st.session_state["selected_category_id"] = selected_category_id

            # 선택된 카테고리의 상품 목록 조회
            if selected_category_id is None:
                # "전체"가 선택되면 모든 상품 조회
                products_in_category = get_products(session)
            else:
                # 특정 카테고리가 선택되면 해당 카테고리의 상품 조회
                products_in_category = get_products_by_category(session, selected_category_id)

            # 이전 카테고리와 비교하여 카테고리 변경 여부 판단
            previous_category_id = st.session_state.get("previous_category_id")

            if products_in_category:
                # 카테고리가 변경되었을 때만 첫 번째 상품 선택
                # (페이지네이션으로 선택한 상품을 유지하기 위함)
                if selected_category_id != previous_category_id:
                    # 카테고리 변경: 첫 번째 상품으로 설정
                    product_id = products_in_category[0].id
                    st.session_state["selected_product_id"] = product_id
                else:
                    # 카테고리 미변경: 현재 product_id 유지
                    # 단, 현재 product_id가 현재 카테고리에 없으면 첫 번째 상품으로 변경
                    product_ids = [p.id for p in products_in_category]
                    if product_id not in product_ids:
                        product_id = products_in_category[0].id
                        st.session_state["selected_product_id"] = product_id

                # 현재 카테고리 ID를 저장 (다음 실행을 위함)
                st.session_state["previous_category_id"] = selected_category_id

    # 상품이 선택되지 않은 경우 경고 표시 후 중단
    if not product_id:
        st.warning("상품을 선택해 주세요.")
        st.stop()

    # 선택된 상품을 데이터베이스에서 조회
    product = get_product_by_id(session, product_id)
    if not product:
        st.error("상품을 찾을 수 없습니다.")
        st.stop()

    # ── 상품 상세 정보 ────────────────────────────────────────
    st.title(f"🔍 {product.name}")

    # ── 상품 페이지네이션 ──────────────────────────────────────
    # 현재 카테고리의 상품 목록에서 현재 상품의 위치를 파악하고 이전/다음 네비게이션 제공
    selected_category_id = st.session_state.get("selected_category_id")

    # "전체" 또는 특정 카테고리의 상품 목록 가져오기
    if selected_category_id is None:
        # "전체"가 선택된 경우 모든 상품 조회
        category_products = get_products(session)
    else:
        # 특정 카테고리가 선택된 경우
        category_products = get_products_by_category(session, selected_category_id)

    if category_products and len(category_products) > 1:
        # 현재 상품의 인덱스 찾기
        current_product_idx = next(
            (i for i, p in enumerate(category_products) if p.id == product_id), None
        )

        if current_product_idx is not None:
            # 이전/다음 상품 네비게이션 버튼 (3열)
            p_col1, p_col2, p_col3 = st.columns([1, 2, 1])

            with p_col1:
                # 이전 상품 버튼
                if st.button(
                    "⬅️ 이전 상품",
                    use_container_width=True,
                    disabled=(current_product_idx == 0),
                ):
                    st.session_state["selected_product_id"] = category_products[
                        current_product_idx - 1
                    ].id
                    st.rerun()

            with p_col2:
                # 현재 상품 위치 표시 (중앙)
                st.markdown(
                    f"<div style='text-align:center; padding:10px;'>"
                    f"<strong>상품 {current_product_idx + 1} / {len(category_products)}</strong>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            with p_col3:
                # 다음 상품 버튼
                if st.button(
                    "다음 상품 ➡️",
                    use_container_width=True,
                    disabled=(current_product_idx == len(category_products) - 1),
                ):
                    st.session_state["selected_product_id"] = category_products[
                        current_product_idx + 1
                    ].id
                    st.rerun()

            st.divider()

    # 2열 레이아웃: 왼쪽(이미지), 오른쪽(정보) - 비율 1:2
    col_img, col_info = st.columns([1, 2])

    with col_img:
        # 상품 이미지 표시 (없으면 플레이스홀더 박스)
        if product.image_url:
            st.image(product.image_url, use_container_width=True)
        else:
            accent = THEME["primary_accent"]
            st.markdown(
                f"<div style='height:200px;background:#233b38;display:flex;"
                f"align-items:center;justify-content:center;border-radius:12px;"
                f"color:{accent};'>🖼️ 이미지 없음</div>",
                unsafe_allow_html=True,
            )

    with col_info:
        # 가격 (큰 글씨, primary_accent 색상)
        st.markdown(
            f"<span class='price-text' style='font-size:1.8rem;'>₩{product.price:,.0f}</span>",
            unsafe_allow_html=True,
        )
        st.write("")

        # 상품 설명
        if product.description:
            st.markdown(product.description)

        # 카테고리 태그 표시 (다대다 관계로 여러 카테고리 가능)
        if product.categories:
            cats = " ".join(
                f"<span class='category-tag'>{cat.name}</span>"
                for cat in product.categories
            )
            st.markdown(f"**카테고리:** {cats}", unsafe_allow_html=True)

    st.divider()

    # ── 상품 속성 섹션 ─────────────────────────────────────────
    # 상품의 유연한 속성들을 표시 (화면크기, 프로세서, 메모리, 배터리, 색상 등 자유로운 형식)
    attributes = get_attributes_by_product(session, product_id)
    attr_count = len(attributes) if attributes else 0
    st.subheader(f"⚙️ 상품 속성 ({attr_count}개)")
    if attributes:
        # 속성을 2열로 표시하여 보기 좋게 정렬
        attr_cols = st.columns(2)
        for i, attr in enumerate(attributes):
            col = attr_cols[i % 2]
            with col:
                st.markdown(
                    f"<div class='product-card' style='padding:1rem;min-height:70px;'>"
                    f"<div style='font-size:0.8rem;color:#888;margin-bottom:0.3rem;text-transform:uppercase;letter-spacing:0.05em;'>{attr.attribute_name}</div>"
                    f"<div style='font-size:1.05rem;font-weight:600;color:{THEME['text']};'>{attr.attribute_value}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
    else:
        st.info("속성 정보 없음")
    st.divider()

    # ── SNS 링크 섹션 ─────────────────────────────────────────
    # 상품에 연결된 SNS 링크(Instagram, TikTok 등)를 가로로 나열
    social_links = get_social_links_by_product(session, product_id)
    if social_links:
        st.subheader("🔗 SNS 링크")
        links_html = ""
        for link in social_links:
            # SNS_ICONS 딕셔너리에서 플랫폼별 아이콘 이모지를 가져옴
            icon = SNS_ICONS.get(link.platform.lower(), "🔗")
            # sns-link 클래스: 인라인 블록 스타일의 링크 버튼
            links_html += (
                f"<a href='{link.url}' target='_blank' class='sns-link'>"
                f"{icon} {link.platform}</a>"
            )
        st.markdown(links_html, unsafe_allow_html=True)
        st.divider()

    # ── 리뷰 섹션 ─────────────────────────────────────────────
    st.subheader("💬 리뷰")

    # 한 페이지에 표시할 리뷰 개수
    REVIEWS_PER_PAGE = 5

    # 해당 상품의 모든 리뷰를 최신순으로 조회
    reviews = get_reviews_by_product(session, product_id)

    if reviews:
        # 평균 별점 계산 및 메트릭 표시
        avg_rating = sum(r.rating for r in reviews) / len(reviews)
        r1, r2 = st.columns(2)
        r1.metric("평균 별점", f"{'⭐' * int(round(avg_rating))} {avg_rating:.1f}")
        r2.metric("리뷰 수", f"{len(reviews)}개")

        # 페이지네이션 설정
        total_pages = (len(reviews) + REVIEWS_PER_PAGE - 1) // REVIEWS_PER_PAGE  # 올림 처리
        current_page = st.session_state.get("review_page", 1)

        # 현재 페이지가 유효한 범위 내에 있는지 확인
        if current_page < 1 or current_page > total_pages:
            current_page = 1
            st.session_state["review_page"] = current_page

        # 현재 페이지의 리뷰 범위 계산
        start_idx = (current_page - 1) * REVIEWS_PER_PAGE
        end_idx = start_idx + REVIEWS_PER_PAGE
        reviews_page = reviews[start_idx:end_idx]

        # 각 리뷰를 카드 형태로 표시 (별점 + 코멘트 + 작성일)
        for review in reviews_page:
            st.markdown(
                f"<div class='product-card'>"
                f"<strong class='star-rating'>{'⭐' * review.rating}</strong> ({review.rating}/5)<br>"
                f"{review.comment or '(내용 없음)'}<br>"
                f"<small style='color:{THEME['primary_accent']}'>"
                f"{review.created_at.strftime('%Y-%m-%d') if review.created_at else ''}"
                f"</small></div>",
                unsafe_allow_html=True,
            )

        # ── 페이지네이션 컨트롤 ──────────────────────────────────
        # 페이지 수가 2개 이상일 때만 페이지네이션 표시
        if total_pages > 1:
            st.divider()
            # 이전/다음 버튼과 현재 페이지 정보를 3열로 표시
            col1, col2, col3 = st.columns([1, 2, 1])

            with col1:
                # 이전 페이지 버튼
                if st.button("⬅️ 이전", use_container_width=True, disabled=(current_page == 1)):
                    st.session_state["review_page"] = current_page - 1
                    st.rerun()

            with col2:
                # 현재 페이지 표시 (중앙 정렬)
                st.markdown(
                    f"<div style='text-align:center; padding:10px;'>"
                    f"<strong>페이지 {current_page} / {total_pages}</strong>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            with col3:
                # 다음 페이지 버튼
                if st.button("다음 ➡️", use_container_width=True, disabled=(current_page == total_pages)):
                    st.session_state["review_page"] = current_page + 1
                    st.rerun()
    else:
        st.info("아직 리뷰가 없습니다. 첫 번째 리뷰를 작성해 보세요!")

    # ── 리뷰 작성 폼 ──────────────────────────────────────────
    # st.form을 사용하여 별점과 코멘트를 입력받고, 제출 시 DB에 저장
    st.subheader("✍️ 리뷰 작성")
    with st.form("review_form"):
        # 별점 슬라이더 (1~5, 기본값 5)
        rating = st.slider("별점", min_value=1, max_value=5, value=5)
        # 리뷰 내용 텍스트 영역
        comment = st.text_area("리뷰 내용", placeholder="상품에 대한 의견을 남겨주세요")
        # 제출 버튼
        submitted = st.form_submit_button("리뷰 등록")

        if submitted:
            if comment.strip():
                # 리뷰를 데이터베이스에 저장하고 페이지 새로고침
                add_review(session, product_id, rating, comment.strip())
                st.success("리뷰가 등록되었습니다!")
                st.rerun()
            else:
                st.warning("리뷰 내용을 입력해 주세요.")

finally:
    # 데이터베이스 세션 닫기
    session.close()
