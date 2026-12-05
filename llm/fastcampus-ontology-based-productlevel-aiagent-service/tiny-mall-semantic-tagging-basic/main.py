"""
tiny-mall-semantic-tagging-basic: DB 레코드 → RDF ABox 변환기

tiny_mall.db의 상품·카테고리·리뷰 데이터를 tbox.ttl 온톨로지 스키마에 맞춰
RDF 트리플(ABox)로 변환합니다.

매핑 규칙:
  - products 테이블 → :Product 클래스
  - categories 테이블 → :Category 클래스
  - reviews 테이블 → :Review 클래스
  - product_categories FK → :belongsToCategory 관계
  - product_attributes EAV → 매핑 테이블 기반 변환

데이터 간극 처리:
  - price <= 0: Skip (TBox 제약 위반)
  - image_url NULL: Skip (트리플 미생성)
  - 비정상 가격(< 1000): rdfs:comment 어노테이션으로 마킹
"""

import sqlite3
import logging
from pathlib import Path
from decimal import Decimal

from rdflib import Graph, Literal, Namespace, RDF, OWL, RDFS, URIRef
from rdflib.namespace import XSD

# ──────────────────────────────────────────────
# 설정
# ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DB_PATH = PROJECT_ROOT / "tiny-mall" / "db" / "tiny_mall.db"
TBOX_PATH = PROJECT_ROOT / "tbox.ttl"
OUTPUT_DIR = BASE_DIR / "output"

# TBox와 동일한 네임스페이스 (tbox.ttl: @prefix : <...ontology2/> .)
MALL = Namespace("https://fastcampus.co.kr/data_online_ontology2/")

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# 데이터 속성 매핑 (DB 컬럼 → TBox 속성)
# ──────────────────────────────────────────────
PRODUCT_PROP_MAP = {
    "name": (MALL["hasName"], None),           # xsd:string (기본)
    "price": (MALL["hasPrice"], XSD.decimal),
    "description": (MALL["hasDescription"], None),
    "image_url": (MALL["hasImage"], XSD.anyURI),
}

# EAV 속성 매핑 (product_attributes.attribute_name → TBox 속성)
ATTR_MAP = {
    # 한국어
    "CPU": "hasCPU",
    "GPU": "hasGPU",
    "RAM": "hasRAM",
    "화면크기": "hasScreenSize",
    "프로세서": "hasCPU",
    "메모리": "hasRAM",
    "저장공간": "hasStorage",
    "해상도": "hasResolution",
    "무게": "hasWeight",
    "배터리": "hasBattery",
    "OS": "hasOS",
    "그래픽카드": "hasGPU",
    "포트": "hasPort",
    # 중국어
    "屏幕尺寸": "hasScreenSize",
    "存储空间": "hasStorage",
    "操作系统": "hasOS",
    "处理器架构": "hasProcessorArchitecture",
    "神经引擎": "hasNeuralEngine",
    "内存带宽": "hasMemoryBandwidth",
    "功耗": "hasPowerConsumption",
    # 영어 변형
    "Battery": "hasBattery",
    "Battery Life": "hasBattery",
    "BatteryLife": "hasBattery",
    "Screen Size": "hasScreenSize",
    "DisplaySize": "hasScreenSize",
    "Display Size": "hasScreenSize",
    "Storage": "hasStorage",
    "SSD": "hasStorage",
    "Weight": "hasWeight",
    "Resolution": "hasResolution",
    "Display Resolution": "hasResolution",
    "Memory": "hasRAM",
    "Graphics": "hasGPU",
    "Operating System": "hasOS",
    "Operating_System": "hasOS",
    "Processor": "hasCPU",
    "Display": "hasScreenSize",
    "Color": "hasColor",
    "Ports": "hasPort",
}

# 카테고리 → Product 서브클래스 매핑
CATEGORY_CLASS_MAP = {
    "노트북": MALL["Electronics"],
    "전자제품": MALL["Electronics"],
    "데스크탑": MALL["Electronics"],
    "태블릿": MALL["Electronics"],
}

# 비정상 가격 임계값 (원 단위)
SUSPICIOUS_PRICE_THRESHOLD = 1000

# ──────────────────────────────────────────────
# SQL 쿼리
# ──────────────────────────────────────────────
PRODUCT_QUERY = """
    SELECT p.id, p.name, p.price, p.description, p.image_url,
           c.id AS cat_id, c.name AS cat_name
    FROM products p
    JOIN product_categories pc ON p.id = pc.product_id
    JOIN categories c ON pc.category_id = c.id
"""

CATEGORY_QUERY = "SELECT id, name, description FROM categories"

REVIEW_QUERY = "SELECT id, product_id, rating, comment FROM reviews"

ATTR_QUERY = """
    SELECT product_id, attribute_name, attribute_value
    FROM product_attributes
    ORDER BY product_id, sort_order
"""


# ──────────────────────────────────────────────
# 검증 함수
# ──────────────────────────────────────────────
def validate_product(row: sqlite3.Row) -> list[str]:
    """태깅 전 입력 검증: TBox 제약 위반 여부를 확인합니다."""
    errors = []
    if not row["name"]:
        errors.append("이름 필수")
    if row["price"] is None or row["price"] <= 0:
        errors.append(f"가격 이상: {row['price']}")
    if row["cat_id"] is None:
        errors.append("카테고리 미연결")
    return errors


def validate_graph(g: Graph, mall: Namespace) -> dict:
    """태깅 후 그래프 검증: 생성된 트리플의 정합성을 확인합니다."""
    stats = {
        "products": 0,
        "categories": 0,
        "reviews": 0,
        "total_triples": len(g),
        "issues": [],
    }

    # Product 개체 검증 (서브클래스 포함)
    product_uris = set()
    for subclass in [mall["Product"], mall["Electronics"], mall["Fashion"], mall["Food"]]:
        for product in g.subjects(RDF.type, subclass):
            product_uris.add(product)

    for product in product_uris:
        stats["products"] += 1
        name = g.value(product, mall["hasName"])
        if name is None:
            stats["issues"].append(f"{product}: hasName 누락")
        price = g.value(product, mall["hasPrice"])
        if price is None:
            stats["issues"].append(f"{product}: hasPrice 누락")
        elif float(price) <= 0:
            stats["issues"].append(f"{product}: hasPrice <= 0")
        cats = list(g.objects(product, mall["belongsToCategory"]))
        if not cats:
            stats["issues"].append(f"{product}: belongsToCategory 누락")

    # Category 개체 수
    for _ in g.subjects(RDF.type, mall["Category"]):
        stats["categories"] += 1

    # Review 개체 수
    for _ in g.subjects(RDF.type, mall["Review"]):
        stats["reviews"] += 1

    return stats


# ──────────────────────────────────────────────
# 태깅 함수
# ──────────────────────────────────────────────
def tag_categories(g: Graph, conn: sqlite3.Connection) -> int:
    """카테고리 개체를 생성합니다."""
    count = 0
    for cat in conn.execute(CATEGORY_QUERY).fetchall():
        cat_uri = MALL[f"category/{cat['id']}"]
        g.add((cat_uri, RDF.type, MALL["Category"]))
        g.add((cat_uri, MALL["hasCategoryName"], Literal(cat["name"])))
        if cat["description"]:
            g.add((cat_uri, MALL["hasDescription"], Literal(cat["description"])))
        count += 1
    return count


def tag_products(g: Graph, conn: sqlite3.Connection) -> dict:
    """상품 개체를 생성합니다. 데이터 간극 처리 포함."""
    result = {"tagged": 0, "skipped": [], "suspicious": []}

    for row in conn.execute(PRODUCT_QUERY).fetchall():
        product_id = row["id"]

        # 태깅 전 검증
        errors = validate_product(row)
        if errors:
            result["skipped"].append((product_id, row["name"], errors))
            logger.warning(f"[SKIP] product/{product_id} ({row['name']}): {errors}")
            continue

        product_uri = MALL[f"product/{product_id}"]

        # rdf:type — 서브클래스가 있으면 서브클래스만 (subClassOf가 Product를 내포)
        # TBox에 AllDisjointClasses(Electronics, Fashion, Food, Product) 선언이 있으므로
        # Product와 Electronics를 동시에 타입 지정하면 OWL 비일관성 발생
        cat_name = row["cat_name"]
        if cat_name in CATEGORY_CLASS_MAP:
            g.add((product_uri, RDF.type, CATEGORY_CLASS_MAP[cat_name]))
        else:
            g.add((product_uri, RDF.type, MALL["Product"]))

        # 데이터 속성 태깅 (매핑 딕셔너리 패턴)
        for col, (prop, dtype) in PRODUCT_PROP_MAP.items():
            val = row[col]
            if val is None:
                continue
            if dtype == XSD.decimal:
                g.add((product_uri, prop, Literal(Decimal(str(val)), datatype=XSD.decimal)))
            elif dtype:
                g.add((product_uri, prop, Literal(val, datatype=dtype)))
            else:
                g.add((product_uri, prop, Literal(str(val))))

        # 카테고리 관계 (Object Property)
        cat_uri = MALL[f"category/{row['cat_id']}"]
        g.add((product_uri, MALL["belongsToCategory"], cat_uri))

        # 비정상 가격 마킹 (rdfs:comment 어노테이션 — TBox에 미정의 속성 사용 방지)
        if row["price"] < SUSPICIOUS_PRICE_THRESHOLD:
            g.add((product_uri, RDFS.comment,
                   Literal(f"의심 가격: {row['price']}원 (임계값 {SUSPICIOUS_PRICE_THRESHOLD}원 미만)", lang="ko")))
            result["suspicious"].append(
                (product_id, row["name"], row["price"])
            )
            logger.warning(
                f"[SUSPICIOUS] product/{product_id} ({row['name']}): "
                f"price={row['price']} (< {SUSPICIOUS_PRICE_THRESHOLD})"
            )

        result["tagged"] += 1

    return result


def tag_reviews(g: Graph, conn: sqlite3.Connection) -> int:
    """리뷰 개체를 생성합니다."""
    count = 0
    for review in conn.execute(REVIEW_QUERY).fetchall():
        review_uri = MALL[f"review/{review['id']}"]
        product_uri = MALL[f"product/{review['product_id']}"]

        g.add((review_uri, RDF.type, MALL["Review"]))
        g.add((review_uri, MALL["reviewOf"], product_uri))
        g.add((
            review_uri,
            MALL["hasRating"],
            Literal(review["rating"], datatype=XSD.integer),
        ))
        if review["comment"]:
            g.add((review_uri, MALL["hasComment"], Literal(review["comment"])))
        count += 1
    return count


def tag_attributes(g: Graph, conn: sqlite3.Connection) -> tuple[int, set]:
    """EAV 속성을 RDF 트리플로 변환합니다 (매핑 테이블 전략).
    Returns: (tagged_count, unmapped_attr_names)
    """
    count = 0
    unmapped = set()
    for attr in conn.execute(ATTR_QUERY).fetchall():
        attr_name = attr["attribute_name"]
        if attr_name not in ATTR_MAP:
            unmapped.add(attr_name)
            continue

        product_uri = MALL[f"product/{attr['product_id']}"]
        prop_name = ATTR_MAP[attr_name]
        g.add((product_uri, MALL[prop_name], Literal(attr["attribute_value"])))
        count += 1
    return count, unmapped


def run_sample_sparql(g: Graph):
    """태깅 결과를 SPARQL로 검증합니다."""
    query = """
    PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>

    SELECT ?name ?price ?catName
    WHERE {
        ?p a mall:Electronics ;
           mall:hasName ?name ;
           mall:hasPrice ?price ;
           mall:belongsToCategory ?c .
        ?c mall:hasCategoryName ?catName .
        FILTER (?price > 2000000)
    }
    ORDER BY DESC(?price)
    LIMIT 5
    """
    logger.info("=== SPARQL: 200만원 초과 Electronics 상품 TOP 5 ===")
    for row in g.query(query):
        logger.info(f"  {row.name} | {row.price}원 | {row.catName}")


# ──────────────────────────────────────────────
# 메인 실행
# ──────────────────────────────────────────────
def main():
    logger.info("=" * 60)
    logger.info("tiny-mall-semantic-tagging-basic: ABox 생성 시작")
    logger.info("=" * 60)

    # 1. TBox 로드
    logger.info(f"\n[1/7] TBox 로드: {TBOX_PATH}")
    g = Graph()
    g.parse(str(TBOX_PATH), format="turtle")
    g.bind("mall", MALL)
    tbox_triples = len(g)
    logger.info(f"  TBox 트리플 수: {tbox_triples}")

    # 2~6. DB 연결 및 태깅 (context manager로 안전하게)
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        # 2. DB 연결
        logger.info(f"\n[2/7] DB 연결: {DB_PATH}")

        # 3. 카테고리 태깅
        logger.info("\n[3/7] 카테고리 태깅")
        cat_count = tag_categories(g, conn)
        logger.info(f"  카테고리 {cat_count}개 태깅 완료")

        # 4. 상품 태깅
        logger.info("\n[4/7] 상품 태깅 (데이터 간극 처리 포함)")
        product_result = tag_products(g, conn)
        logger.info(f"  태깅 완료: {product_result['tagged']}건")
        logger.info(f"  건너뜀 (price<=0): {len(product_result['skipped'])}건")
        logger.info(f"  의심 가격 마킹: {len(product_result['suspicious'])}건")

        # 5. 리뷰 태깅
        logger.info("\n[5/7] 리뷰 태깅")
        review_count = tag_reviews(g, conn)
        logger.info(f"  리뷰 {review_count}건 태깅 완료")

        # 6. EAV 속성 태깅
        logger.info("\n[6/7] EAV 속성 태깅")
        attr_count, unmapped_attrs = tag_attributes(g, conn)
        logger.info(f"  EAV 속성 {attr_count}건 태깅 완료")
        if unmapped_attrs:
            logger.warning(f"  매핑되지 않은 EAV 속성명 {len(unmapped_attrs)}개: {sorted(unmapped_attrs)}")

    # 7. 검증
    logger.info("\n[7/7] 태깅 후 검증")
    stats = validate_graph(g, MALL)
    abox_triples = stats["total_triples"] - tbox_triples
    logger.info(f"  총 트리플 수: {stats['total_triples']} (TBox: {tbox_triples}, ABox: {abox_triples})")
    logger.info(f"  Product 개체: {stats['products']}개")
    logger.info(f"  Category 개체: {stats['categories']}개")
    logger.info(f"  Review 개체: {stats['reviews']}개")
    if stats["issues"]:
        logger.warning(f"  검증 이슈 {len(stats['issues'])}건:")
        for issue in stats["issues"]:
            logger.warning(f"    - {issue}")
    else:
        logger.info("  검증 통과: 이슈 없음")

    # SPARQL 샘플 질의
    run_sample_sparql(g)

    # 직렬화 (Turtle, JSON-LD)
    OUTPUT_DIR.mkdir(exist_ok=True)
    ttl_path = OUTPUT_DIR / "abox.ttl"
    g.serialize(str(ttl_path), format="turtle")
    logger.info(f"\n출력 파일: {ttl_path}")

    jsonld_path = OUTPUT_DIR / "abox.jsonld"
    g.serialize(str(jsonld_path), format="json-ld")
    logger.info(f"출력 파일: {jsonld_path}")

    # 건너뛴 상품 리포트
    if product_result["skipped"]:
        report_path = OUTPUT_DIR / "skipped_products.txt"
        with open(report_path, "w") as f:
            f.write("# 건너뛴 상품 목록 (TBox 제약 위반)\n\n")
            for pid, name, errors in product_result["skipped"]:
                f.write(f"product/{pid}: {name}\n")
                for err in errors:
                    f.write(f"  - {err}\n")
                f.write("\n")
        logger.info(f"출력 파일: {report_path}")

    logger.info("\nABox 생성 완료!")


if __name__ == "__main__":
    main()
