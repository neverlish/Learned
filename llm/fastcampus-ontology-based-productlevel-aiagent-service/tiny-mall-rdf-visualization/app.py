import streamlit as st
import pandas as pd
import plotly.express as px
from SPARQLWrapper import SPARQLWrapper, JSON
from streamlit_agraph import agraph, Node, Edge, Config

# --- Fuseki 설정 ---
FUSEKI_URL = "http://localhost:3030/mall/sparql"
PREFIX = "https://fastcampus.co.kr/data_online_ontology2/"


# --- SPARQL 유틸 ---
@st.cache_data(ttl=300)
def query_fuseki(sparql_str: str) -> pd.DataFrame:
    """SPARQL 질의 실행 후 DataFrame 반환"""
    sparql = SPARQLWrapper(FUSEKI_URL)
    sparql.setQuery(sparql_str)
    sparql.setReturnFormat(JSON)
    results = sparql.query().convert()
    bindings = results["results"]["bindings"]
    rows = [{k: v["value"] for k, v in r.items()} for r in bindings]
    return pd.DataFrame(rows)


def short_uri(uri: str) -> str:
    """URI에서 로컬 이름 추출"""
    if "/" in uri:
        return uri.rsplit("/", 1)[-1]
    if "#" in uri:
        return uri.rsplit("#", 1)[-1]
    return uri


# --- SPARQL 질의 ---
PRODUCTS_QUERY = f"""
PREFIX mall: <{PREFIX}>
SELECT ?name ?price ?catName ?type ?image ?description
WHERE {{
    ?p a ?type .
    ?p mall:hasName ?name .
    ?p mall:hasPrice ?price .
    ?p mall:belongsToCategory ?cat .
    ?cat mall:hasCategoryName ?catName .
    OPTIONAL {{ ?p mall:hasImage ?image }}
    OPTIONAL {{ ?p mall:hasDescription ?description }}
    FILTER(?type IN (mall:Product, mall:Electronics, mall:Fashion, mall:Food))
}}
"""

RATINGS_QUERY = f"""
PREFIX mall: <{PREFIX}>
SELECT ?name (AVG(?rating) AS ?avgRating) (COUNT(?r) AS ?cnt)
WHERE {{
    ?p mall:hasName ?name .
    ?r mall:reviewOf ?p .
    ?r mall:hasRating ?rating .
}}
GROUP BY ?name
"""

TRIPLES_QUERY = f"""
PREFIX mall: <{PREFIX}>
SELECT ?s ?p ?o
WHERE {{
    ?s ?p ?o .
    FILTER(!isBlank(?s) && !isBlank(?o))
    FILTER(STRSTARTS(STR(?s), "{PREFIX}") || STRSTARTS(STR(?p), "{PREFIX}"))
}}
LIMIT 300
"""

CLASS_QUERY = f"""
PREFIX mall: <{PREFIX}>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?instance ?type
WHERE {{
    ?instance rdf:type ?type .
    FILTER(STRSTARTS(STR(?type), "{PREFIX}"))
}}
"""


# --- 그래프 시각화 ---
NODE_STYLE = {
    "Product": {"color": "#FF6B6B", "size": 25},
    "Electronics": {"color": "#FF6B6B", "size": 25},
    "Fashion": {"color": "#E056A0", "size": 25},
    "Food": {"color": "#FF9F43", "size": 25},
    "Category": {"color": "#4ECDC4", "size": 40},
    "Review": {"color": "#95A5A6", "size": 15},
    "PositiveReview": {"color": "#2ECC71", "size": 15},
    "NegativeReview": {"color": "#E74C3C", "size": 15},
}
DEFAULT_STYLE = {"color": "#74B9FF", "size": 20}


def render_graph(df_triples: pd.DataFrame, type_map: dict):
    """트리플을 노드-엣지 그래프로 렌더링"""
    nodes, edges, seen = [], [], set()

    for _, row in df_triples.iterrows():
        s = short_uri(row["s"])
        o = short_uri(str(row["o"]))
        p = short_uri(row["p"])

        if s not in seen:
            node_type = type_map.get(row["s"])
            style = NODE_STYLE.get(node_type, DEFAULT_STYLE)
            nodes.append(Node(id=s, label=s, color=style["color"], size=style["size"]))
            seen.add(s)

        if o not in seen:
            node_type = type_map.get(str(row["o"]))
            style = NODE_STYLE.get(node_type, DEFAULT_STYLE)
            nodes.append(Node(id=o, label=o, color=style["color"], size=style["size"]))
            seen.add(o)

        edges.append(Edge(source=s, target=o, label=p))

    config = Config(
        width=900,
        height=600,
        directed=True,
        nodeHighlightBehavior=True,
        highlightColor="#F7DC6F",
        collapsible=True,
    )
    agraph(nodes, edges, config)


# --- 메인 앱 ---
st.set_page_config(page_title="쇼핑몰 지식 그래프", layout="wide")
st.title("쇼핑몰 지식 그래프 대시보드")

try:
    df_products = query_fuseki(PRODUCTS_QUERY)
except Exception as e:
    st.error(f"Fuseki 서버 연결 실패: {e}")
    st.info("localhost:3030 에서 Fuseki 서버가 실행 중이고 'mall' 데이터셋이 로드되어 있는지 확인하세요.")
    st.stop()

if df_products.empty:
    st.warning("상품 데이터가 없습니다. tbox.ttl과 abox.ttl이 Fuseki에 로드되어 있는지 확인하세요.")
    st.stop()

# 타입 변환
df_products["price"] = df_products["price"].astype(float)
df_products["type"] = df_products["type"].apply(short_uri)

# 사이드바 필터
st.sidebar.header("필터")
categories = df_products["catName"].unique().tolist()
selected = st.sidebar.multiselect("카테고리 필터", categories, default=categories)
filtered = df_products[df_products["catName"].isin(selected)]

# 가격 범위 필터
price_min, price_max = int(df_products["price"].min()), int(df_products["price"].max())
if price_min < price_max:
    price_range = st.sidebar.slider(
        "가격 범위 (원)",
        min_value=price_min,
        max_value=price_max,
        value=(price_min, price_max),
        format="%d원",
    )
    filtered = filtered[(filtered["price"] >= price_range[0]) & (filtered["price"] <= price_range[1])]

# 탭 구성
tab1, tab2, tab3 = st.tabs(["상품 목록", "차트 분석", "그래프 탐색"])

# --- 탭 1: 상품 목록 ---
with tab1:
    st.subheader(f"상품 목록 ({len(filtered)}건)")
    display_df = filtered[["name", "price", "catName", "type"]].copy()
    display_df.columns = ["상품명", "가격", "카테고리", "상품유형"]
    display_df["가격"] = display_df["가격"].apply(lambda x: f"{x:,.0f}원")
    st.dataframe(display_df, use_container_width=True, hide_index=True)

# --- 탭 2: 차트 분석 ---
with tab2:
    col1, col2 = st.columns(2)

    # 카테고리별 상품 분포 파이 차트
    with col1:
        cat_counts = filtered.groupby("catName").size().reset_index(name="count")
        fig_pie = px.pie(
            cat_counts,
            names="catName",
            values="count",
            title="카테고리별 상품 분포",
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # 상품별 가격 비교 바 차트
    with col2:
        fig_bar = px.bar(
            filtered.sort_values("price", ascending=False),
            x="name",
            y="price",
            color="catName",
            title="상품별 가격 비교",
            labels={"name": "상품명", "price": "가격 (원)", "catName": "카테고리"},
        )
        fig_bar.update_xaxes(tickangle=45)
        st.plotly_chart(fig_bar, use_container_width=True)

    # 평점 데이터
    try:
        df_ratings = query_fuseki(RATINGS_QUERY)
        if not df_ratings.empty:
            df_ratings["avgRating"] = df_ratings["avgRating"].astype(float)
            df_ratings["cnt"] = df_ratings["cnt"].astype(int)

            merged = filtered.merge(df_ratings, on="name", how="inner")
            if not merged.empty:
                st.subheader("가격 vs 평점 분석")
                fig_scatter = px.scatter(
                    merged,
                    x="price",
                    y="avgRating",
                    text="name",
                    size="cnt",
                    color="catName",
                    title="가격 vs 평균 평점",
                    labels={
                        "price": "가격 (원)",
                        "avgRating": "평균 평점",
                        "cnt": "리뷰 수",
                        "catName": "카테고리",
                    },
                )
                fig_scatter.update_traces(textposition="top center")
                st.plotly_chart(fig_scatter, use_container_width=True)
            else:
                st.info("필터링된 상품에 대한 리뷰 데이터가 없습니다.")
        else:
            st.info("리뷰 데이터가 없습니다.")
    except Exception:
        st.info("리뷰 데이터를 조회할 수 없습니다.")

# --- 탭 3: 그래프 탐색 ---
with tab3:
    st.subheader("지식 그래프 탐색기")
    st.caption("노드를 드래그하거나 클릭하여 관계를 탐색할 수 있습니다.")

    try:
        # 타입 맵 구축
        df_classes = query_fuseki(CLASS_QUERY)
        type_map = {}
        if not df_classes.empty:
            for _, row in df_classes.iterrows():
                type_map[row["instance"]] = short_uri(row["type"])

        # 트리플 조회 및 렌더링
        df_triples = query_fuseki(TRIPLES_QUERY)
        if not df_triples.empty:
            render_graph(df_triples, type_map)

            # 범례
            st.markdown("---")
            st.markdown("**노드 색상 범례**")
            legend_cols = st.columns(len(NODE_STYLE))
            for col, (label, style) in zip(legend_cols, NODE_STYLE.items()):
                col.markdown(
                    f'<span style="color:{style["color"]}; font-size:20px;">&#9679;</span> {label}',
                    unsafe_allow_html=True,
                )
        else:
            st.warning("트리플 데이터가 없습니다.")
    except Exception as e:
        st.error(f"그래프 데이터 조회 실패: {e}")
