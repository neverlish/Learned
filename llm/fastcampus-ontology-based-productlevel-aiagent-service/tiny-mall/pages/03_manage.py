"""
관리자 페이지 - 상품/카테고리/SNS 링크 관리 (CRUD)

3개의 탭으로 구성:
1. 상품 관리 - 상품 추가, 수정, 삭제
2. 카테고리 관리 - 카테고리 추가, 삭제
3. SNS 링크 관리 - 상품별 SNS 링크 추가, 삭제

모든 변경사항은 즉시 SQLite 데이터베이스에 반영됩니다.
"""
import streamlit as st
import sys
import os

# 부모 디렉토리를 경로에 추가하여 utils 패키지를 import 할 수 있게 함
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# 신선한 민트 테마 테마 CSS
from utils.config import CUSTOM_CSS
# 데이터베이스 CRUD 함수들
from utils.database import (
    get_session,
    get_products,               # 전체 상품 목록 조회
    get_categories,             # 전체 카테고리 목록 조회
    get_product_by_id,          # ID로 상품 조회
    add_product,                # 새 상품 추가 (카테고리 연결 포함)
    update_product,             # 상품 정보 수정
    delete_product,             # 상품 삭제 (cascade로 리뷰/SNS링크도 삭제)
    add_category,               # 새 카테고리 추가
    delete_category,            # 카테고리 삭제
    get_social_links_by_product,  # 특정 상품의 SNS 링크 조회
    add_social_link,            # 새 SNS 링크 추가
    delete_social_link,         # SNS 링크 삭제
)

# ── 페이지 설정 ──────────────────────────────────────────────
st.set_page_config(page_title="관리자 - Tiny-Mall", page_icon="⚙️", layout="wide")
# 신선한 민트 테마 테마 CSS 적용
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.title("⚙️ 관리자 패널")

# 데이터베이스 세션 생성
session = get_session()
try:
    # 3개의 관리 탭 생성
    tab_product, tab_category, tab_sns = st.tabs(
        ["📦 상품 관리", "📂 카테고리 관리", "🔗 SNS 링크 관리"]
    )

    # ══════════════════════════════════════════════════════════
    # 탭 1: 상품 관리 (추가 / 수정 / 삭제)
    # ══════════════════════════════════════════════════════════
    with tab_product:
        # ── 상품 추가 폼 ──────────────────────────────────────
        st.subheader("상품 추가")
        categories = get_categories(session)

        with st.form("add_product_form"):
            # 상품 기본 정보 입력 필드
            name = st.text_input("상품명", placeholder="상품 이름을 입력하세요")
            description = st.text_area("상품 설명", placeholder="상품에 대한 설명")
            price = st.number_input("가격 (원)", min_value=0, step=100, value=0)
            image_url = st.text_input(
                "이미지 URL", placeholder="https://example.com/image.jpg"
            )

            # 카테고리 다중 선택 (multiselect)
            if categories:
                cat_names = [cat.name for cat in categories]
                selected_cats = st.multiselect("카테고리", cat_names)
            else:
                selected_cats = []
                st.caption("카테고리가 없습니다. 먼저 카테고리를 추가해 주세요.")

            # 폼 제출 버튼 (primary 타입: 강조 색상)
            submitted = st.form_submit_button("상품 추가", type="primary")
            if submitted:
                # 입력값 검증: 상품명 필수, 가격은 0보다 커야 함
                if not name.strip():
                    st.error("상품명을 입력해 주세요.")
                elif price <= 0:
                    st.error("가격은 0보다 커야 합니다.")
                else:
                    # 선택된 카테고리명을 ID 목록으로 변환
                    cat_ids = [
                        cat.id for cat in categories if cat.name in selected_cats
                    ]
                    # 상품을 DB에 저장 (product_categories 매핑도 함께 생성)
                    add_product(
                        session,
                        name=name.strip(),
                        description=description.strip(),
                        price=price,
                        image_url=image_url.strip() or None,
                        category_ids=cat_ids,
                    )
                    st.success(f"'{name}' 상품이 추가되었습니다!")
                    st.rerun()  # 페이지 새로고침으로 변경사항 반영

        st.divider()

        # ── 상품 목록: 수정 및 삭제 ───────────────────────────
        st.subheader("상품 목록")
        products = get_products(session)

        if not products:
            st.info("등록된 상품이 없습니다.")
        else:
            # 각 상품을 접을 수 있는 expander로 표시
            for product in products:
                with st.expander(
                    f"📦 {product.name} - ₩{product.price:,.0f}", expanded=False
                ):
                    # 각 상품마다 고유한 폼 키를 사용하여 수정 폼 생성
                    with st.form(f"edit_{product.id}"):
                        edit_name = st.text_input("상품명", value=product.name)
                        edit_desc = st.text_area(
                            "설명", value=product.description or ""
                        )
                        edit_price = st.number_input(
                            "가격",
                            min_value=0,
                            step=100,
                            value=int(product.price),
                        )
                        edit_image = st.text_input(
                            "이미지 URL", value=product.image_url or ""
                        )

                        # 저장/삭제 버튼을 2열로 배치
                        col_save, col_del = st.columns(2)
                        save = col_save.form_submit_button("저장")
                        remove = col_del.form_submit_button("삭제", type="secondary")

                        # 저장 버튼: 상품 정보 업데이트
                        if save:
                            update_product(
                                session,
                                product.id,
                                name=edit_name.strip(),
                                description=edit_desc.strip(),
                                price=edit_price,
                                image_url=edit_image.strip() or None,
                            )
                            st.success("상품이 수정되었습니다!")
                            st.rerun()

                        # 삭제 버튼: 상품 및 관련 데이터(리뷰, SNS링크) cascade 삭제
                        if remove:
                            delete_product(session, product.id)
                            st.success(f"'{product.name}' 상품이 삭제되었습니다.")
                            st.rerun()

    # ══════════════════════════════════════════════════════════
    # 탭 2: 카테고리 관리 (추가 / 삭제)
    # ══════════════════════════════════════════════════════════
    with tab_category:
        # ── 카테고리 추가 폼 ──────────────────────────────────
        st.subheader("카테고리 추가")

        with st.form("add_category_form"):
            cat_name = st.text_input("카테고리명", placeholder="새 카테고리 이름")
            cat_desc = st.text_input(
                "카테고리 설명", placeholder="카테고리에 대한 간단한 설명"
            )
            cat_submit = st.form_submit_button("카테고리 추가", type="primary")

            if cat_submit:
                if not cat_name.strip():
                    st.error("카테고리명을 입력해 주세요.")
                else:
                    # 카테고리명은 unique 제약이 있음 (중복 불가)
                    add_category(
                        session, name=cat_name.strip(), description=cat_desc.strip()
                    )
                    st.success(f"'{cat_name}' 카테고리가 추가되었습니다!")
                    st.rerun()

        st.divider()

        # ── 카테고리 목록 및 삭제 ─────────────────────────────
        st.subheader("카테고리 목록")
        categories = get_categories(session)

        if not categories:
            st.info("등록된 카테고리가 없습니다.")
        else:
            # 각 카테고리를 이름, 설명, 삭제 버튼으로 3열 배치
            for cat in categories:
                col_name, col_desc, col_btn = st.columns([2, 3, 1])
                col_name.write(f"**{cat.name}**")
                col_desc.write(cat.description or "-")
                if col_btn.button("삭제", key=f"del_cat_{cat.id}"):
                    delete_category(session, cat.id)
                    st.success(f"'{cat.name}' 카테고리가 삭제되었습니다.")
                    st.rerun()

    # ══════════════════════════════════════════════════════════
    # 탭 3: SNS 링크 관리 (추가 / 삭제)
    # ══════════════════════════════════════════════════════════
    with tab_sns:
        # ── SNS 링크 추가 폼 ──────────────────────────────────
        st.subheader("SNS 링크 추가")

        products = get_products(session)

        if not products:
            st.info("먼저 상품을 등록해 주세요.")
        else:
            with st.form("add_sns_form"):
                # 상품 선택 드롭다운
                product_options = {
                    f"{p.name} (₩{p.price:,.0f})": p.id for p in products
                }
                selected_product = st.selectbox(
                    "상품 선택", list(product_options.keys())
                )

                # SNS 플랫폼 선택 (지원 플랫폼 목록)
                platform = st.selectbox(
                    "플랫폼",
                    ["instagram", "tiktok", "youtube", "twitter", "facebook", "blog"],
                )

                # SNS URL 입력
                url = st.text_input("URL", placeholder="https://...")

                sns_submit = st.form_submit_button("SNS 링크 추가", type="primary")
                if sns_submit:
                    if not url.strip():
                        st.error("URL을 입력해 주세요.")
                    else:
                        # SNS 링크를 DB에 저장
                        add_social_link(
                            session,
                            product_id=product_options[selected_product],
                            platform=platform,
                            url=url.strip(),
                        )
                        st.success("SNS 링크가 추가되었습니다!")
                        st.rerun()

            st.divider()

            # ── 등록된 SNS 링크 목록 ──────────────────────────
            # 상품별로 그룹화하여 표시
            st.subheader("등록된 SNS 링크")
            for product in products:
                links = get_social_links_by_product(session, product.id)
                if links:
                    st.markdown(f"**{product.name}**")
                    # 각 링크를 플랫폼명, URL, 삭제 버튼으로 3열 배치
                    for link in links:
                        col_plat, col_url, col_del = st.columns([1, 4, 1])
                        col_plat.write(link.platform)
                        col_url.write(link.url)
                        if col_del.button("삭제", key=f"del_sns_{link.id}"):
                            delete_social_link(session, link.id)
                            st.rerun()

finally:
    # 데이터베이스 세션 닫기 (리소스 누수 방지)
    session.close()
