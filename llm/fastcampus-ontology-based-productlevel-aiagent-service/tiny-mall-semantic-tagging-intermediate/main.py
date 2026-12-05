"""
tiny-mall-semantic-tagging-intermediate: 시맨틱 레이어를 통한 ABox 생성기

basic 버전의 직접 매핑(DB→RDF)에 더해, 시맨틱 레이어를 추가합니다:
  1) 스펙 정규화: EAV 원시값에서 숫자 추출, 키 통합, 단위 변환
  2) 상황 추론: 정규화된 스펙 조합으로 용도·상황·가격대·휴대성 추론
  3) 트리플 생성: 추론 결과를 hasPurpose, hasSituation 등 RDF 트리플로 변환

파이프라인:
  TBox 로드 → DB 조회 → 직접 매핑 → 스펙 정규화 → 상황 추론 → 직렬화
"""

import re
import sqlite3
import logging
from pathlib import Path
from decimal import Decimal

from rdflib import Graph, Literal, Namespace, RDF, RDFS
from rdflib.namespace import XSD

# ──────────────────────────────────────────────
# 설정
# ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DB_PATH = PROJECT_ROOT / "tiny-mall" / "db" / "tiny_mall.db"
TBOX_PATH = PROJECT_ROOT / "tbox.ttl"
OUTPUT_DIR = BASE_DIR / "output"

MALL = Namespace("https://fastcampus.co.kr/data_online_ontology2/")

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# 추론 임계값 (도메인 전문가 조정 가능)
# ──────────────────────────────────────────────
PORTABLE_WEIGHT_KG = 2.0       # 2kg 미만 → 휴대 가능
ULTRALIGHT_KG = 1.5            # 1.5kg 미만 → 초경량
LONG_BATTERY_WH = 60           # 60Wh 이상 → 장시간 사용
PREMIUM_PRICE = 2_000_000      # 200만원 이상 → 프리미엄
MIDRANGE_PRICE = 800_000       # 80만원 이상 → 중급
HIGH_PERF_RAM_GB = 32          # 32GB 이상 → 고성능
LARGE_SCREEN_INCH = 15         # 15인치 이상 → 대화면
SMALL_SCREEN_INCH = 13         # 13인치 이하 → 소형

SUSPICIOUS_PRICE_THRESHOLD = 1000

# ──────────────────────────────────────────────
# 속성 키 정규화 (KEY_ALIAS)
# 한국어·영어·중국어 변형을 표준 키로 통합
# ──────────────────────────────────────────────
KEY_ALIAS: dict[str, str] = {
    # 무게 → weight
    "무게": "weight", "Weight": "weight", "重量": "weight",
    # 메모리 → ram
    "메모리": "ram", "RAM": "ram", "Memory": "ram", "내존대역폭": "ram",
    # 배터리 → battery
    "배터리": "battery", "Battery": "battery", "Battery Life": "battery",
    "BatteryLife": "battery", "Battery_Life": "battery", "Battery_Time": "battery",
    "배터리 사용 시간": "battery", "배터리 시간": "battery",
    "배터리수명": "battery", "배터리시간": "battery", "배터리용량": "battery",
    "电池容量": "battery",
    # 화면 → screen
    "화면크기": "screen", "화면 크기": "screen", "Screen Size": "screen",
    "DisplaySize": "screen", "Display_Size": "screen", "Display Size": "screen",
    "Display": "screen", "屏幕尺寸": "screen",
    # GPU → gpu
    "GPU": "gpu", "그래픽카드": "gpu", "Graphics": "gpu",
    # CPU → cpu
    "CPU": "cpu", "프로세서": "cpu", "Processor": "cpu",
    "处理器类型": "cpu", "处理器架构": "cpu",
    # 저장공간 → storage
    "저장공간": "storage", "Storage": "storage", "SSD": "storage", "存储空间": "storage",
    # 해상도 → resolution
    "해상도": "resolution", "Resolution": "resolution", "Display Resolution": "resolution",
    "디스플레이해상도": "resolution", "화면해상도": "resolution",
    "屏幕分辨率": "resolution", "分辨率": "resolution",
    # OS → os
    "OS": "os", "Operating_System": "os", "Operating System": "os", "操作系统": "os",
    # 색상 → color
    "색상": "color", "Color": "color", "颜色": "color",
    # 포트 → port
    "포트": "port", "Ports": "port", "Connector": "port", "연결방식": "port",
}

# EAV 속성명 → TBox 데이터 속성 매핑 (직접 매핑용)
SPEC_TO_RDF: dict[str, str] = {
    "CPU": "hasCPU", "프로세서": "hasCPU", "Processor": "hasCPU",
    "处理器类型": "hasCPU", "处理器架构": "hasProcessorArchitecture",
    "GPU": "hasGPU", "그래픽카드": "hasGPU", "Graphics": "hasGPU",
    "RAM": "hasRAM", "메모리": "hasRAM", "Memory": "hasRAM",
    "화면크기": "hasScreenSize", "화면 크기": "hasScreenSize",
    "Screen Size": "hasScreenSize", "DisplaySize": "hasScreenSize",
    "Display_Size": "hasScreenSize", "Display Size": "hasScreenSize",
    "Display": "hasScreenSize", "屏幕尺寸": "hasScreenSize",
    "저장공간": "hasStorage", "Storage": "hasStorage", "SSD": "hasStorage",
    "存储空间": "hasStorage",
    "해상도": "hasResolution", "Resolution": "hasResolution",
    "Display Resolution": "hasResolution", "디스플레이해상도": "hasResolution",
    "화면해상도": "hasResolution", "屏幕分辨率": "hasResolution", "分辨率": "hasResolution",
    "무게": "hasWeight", "Weight": "hasWeight", "重量": "hasWeight",
    "배터리": "hasBattery", "Battery": "hasBattery", "Battery Life": "hasBattery",
    "BatteryLife": "hasBattery", "Battery_Life": "hasBattery",
    "Battery_Time": "hasBattery",
    "배터리 사용 시간": "hasBattery", "배터리 시간": "hasBattery",
    "배터리수명": "hasBattery", "배터리시간": "hasBattery", "배터리용량": "hasBattery",
    "电池容量": "hasBattery",
    "OS": "hasOS", "Operating_System": "hasOS", "Operating System": "hasOS",
    "操作系统": "hasOS",
    "색상": "hasColor", "Color": "hasColor", "颜色": "hasColor",
    "포트": "hasPort", "Ports": "hasPort", "Connector": "hasPort",
    "연결방식": "hasPort",
    "神经引擎": "hasNeuralEngine",
    "内存带宽": "hasMemoryBandwidth",
    "功耗": "hasPowerConsumption",
}

# 카테고리 → Product 서브클래스 매핑
CATEGORY_CLASS_MAP: dict[str, any] = {
    "노트북": MALL["Electronics"],
    "전자제품": MALL["Electronics"],
    "데스크탑": MALL["Electronics"],
    "태블릿": MALL["Electronics"],
}

# 데이터 속성 매핑 (DB 컬럼 → TBox 속성)
PRODUCT_PROP_MAP = {
    "name": (MALL["hasName"], None),
    "price": (MALL["hasPrice"], XSD.decimal),
    "description": (MALL["hasDescription"], None),
    "image_url": (MALL["hasImage"], XSD.anyURI),
}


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
# Step 1: 스펙 정규화 함수
# ──────────────────────────────────────────────
def parse_number(val: str) -> float | None:
    """문자열에서 첫 번째 숫자를 추출합니다."""
    nums = re.findall(r"[\d.]+", val)
    return float(nums[0]) if nums else None


def parse_weight_kg(val: str) -> float | None:
    """무게 문자열을 kg 단위 숫자로 변환합니다."""
    num = parse_number(val)
    if num is None:
        return None
    if "lb" in val.lower():
        return round(num * 0.4536, 2)
    if num > 10:  # g → kg 변환 (예: 1600 → 1.6)
        return round(num / 1000, 2)
    return num


def parse_cpu_cores(val: str) -> int | None:
    """CPU 문자열에서 코어 수를 추출합니다."""
    match = re.search(r"(\d+)\s*코어|(\d+)\s*[Cc]ore", val)
    if match:
        return int(match.group(1) or match.group(2))
    return None


def normalize_attrs(raw_attrs: dict[str, str]) -> dict:
    """EAV 원시 딕셔너리를 정규화된 스펙 딕셔너리로 변환합니다.

    Returns:
        {
            "weight_kg": float | None,
            "battery_wh": float | None,
            "ram_gb": float | None,
            "screen_inch": float | None,
            "has_gpu": bool,
            "gpu_name": str | None,
            "cpu_cores": int | None,
        }
    """
    specs: dict = {}
    for key, val in raw_attrs.items():
        std_key = KEY_ALIAS.get(key)
        if not std_key:
            continue

        if std_key == "weight":
            specs["weight_kg"] = parse_weight_kg(val)
        elif std_key == "battery":
            specs["battery_wh"] = parse_number(val)
        elif std_key == "ram":
            specs["ram_gb"] = parse_number(val)
        elif std_key == "screen":
            specs["screen_inch"] = parse_number(val)
        elif std_key == "gpu":
            specs["has_gpu"] = True
            specs["gpu_name"] = val
        elif std_key == "cpu":
            specs["cpu_cores"] = parse_cpu_cores(val)
    return specs


# ──────────────────────────────────────────────
# Step 2: 상황 추론 함수
# ──────────────────────────────────────────────
def infer_purpose(specs: dict) -> list[str]:
    """정규화된 스펙에서 용도(Purpose)를 추론합니다.

    규칙:
      - GPU 존재 (RTX/GeForce) → 게이밍, 영상편집, 3D 렌더링
      - GPU 존재 (기타) → 영상편집, 3D 렌더링
      - RAM ≥ 32GB → 개발, 데이터 분석
    """
    purposes = []

    # 규칙 1: GPU → 게이밍/영상편집/3D
    if specs.get("has_gpu"):
        gpu = specs.get("gpu_name", "")
        if "RTX" in gpu or "GeForce" in gpu:
            purposes.append("게이밍")
        purposes.append("영상편집")
        purposes.append("3D 렌더링")

    # 규칙 2: 고성능 RAM → 개발/데이터분석
    ram = specs.get("ram_gb")
    if ram and ram >= HIGH_PERF_RAM_GB:
        purposes.append("개발")
        purposes.append("데이터 분석")

    return purposes


def infer_situation(specs: dict) -> list[str]:
    """정규화된 스펙에서 사용 상황(Situation)을 추론합니다.

    규칙:
      - 초경량(<1.5kg) + 장시간 배터리(≥60Wh) → 출장, 카페, 야외
      - 휴대 가능(<2kg) → 사무실, 이동 업무
      - 무거움(≥2kg) → 고정 데스크
    """
    situations = []
    w = specs.get("weight_kg")
    b = specs.get("battery_wh")

    if w and w < ULTRALIGHT_KG and b and b >= LONG_BATTERY_WH:
        situations.extend(["출장", "카페", "야외"])
    elif w and w < PORTABLE_WEIGHT_KG:
        situations.extend(["사무실", "이동 업무"])
    elif w and w >= PORTABLE_WEIGHT_KG:
        situations.append("고정 데스크")

    # GPU 존재 시 스튜디오 상황 추가
    if specs.get("has_gpu"):
        situations.append("스튜디오")

    return situations


def infer_screen_usage(specs: dict) -> list[str]:
    """화면 크기에서 추가 사용 상황을 추론합니다.

    규칙:
      - ≥15인치 → 멀티태스킹, 고정 데스크
      - ≤13인치 → 이동용
    """
    inch = specs.get("screen_inch")
    if inch is None:
        return []
    uses = []
    if inch >= LARGE_SCREEN_INCH:
        uses.append("멀티태스킹")
        uses.append("고정 데스크")
    elif inch <= SMALL_SCREEN_INCH:
        uses.append("이동용")
    return uses


def infer_price_range(price: float) -> str | None:
    """가격에서 가격대를 추론합니다.

    규칙:
      - ≥200만원 → 프리미엄
      - ≥80만원 → 중급
      - >0 → 보급형
      - ≤0 → None (추론 불가)
    """
    if price <= 0:
        return None
    if price >= PREMIUM_PRICE:
        return "프리미엄"
    elif price >= MIDRANGE_PRICE:
        return "중급"
    else:
        return "보급형"


# ──────────────────────────────────────────────
# Step 3: 트리플 생성 함수
# ──────────────────────────────────────────────
def tag_context(g: Graph, uri, specs: dict, price: float) -> dict:
    """추론된 상황 정보를 RDF 트리플로 생성합니다.

    생성되는 속성:
      - hasPurpose: 용도 (영상편집, 게이밍, 개발 등)
      - hasSituation: 상황 (출장, 사무실, 스튜디오 등)
      - hasPriceRange: 가격대 (프리미엄, 중급, 보급형)
      - hasPortability: 휴대성 (휴대 가능, 거치형)
      - isIncomplete: 데이터 간극 표시
    """
    result = {"purposes": [], "situations": [], "price_range": None, "portability": None, "incomplete": False}

    # 용도 태깅
    purposes = infer_purpose(specs)
    for p in purposes:
        g.add((uri, MALL["hasPurpose"], Literal(p)))
    result["purposes"] = purposes

    # 상황 태깅
    situations = infer_situation(specs)
    for s in situations:
        g.add((uri, MALL["hasSituation"], Literal(s)))

    # 화면 크기 기반 상황 보충
    screen_uses = infer_screen_usage(specs)
    for u in screen_uses:
        g.add((uri, MALL["hasSituation"], Literal(u)))
    result["situations"] = situations + screen_uses

    # 가격대 분류
    tier = infer_price_range(price)
    if tier:
        g.add((uri, MALL["hasPriceRange"], Literal(tier)))
    result["price_range"] = tier

    # 휴대성 판단
    w = specs.get("weight_kg")
    if w:
        label = "휴대 가능" if w < PORTABLE_WEIGHT_KG else "거치형"
        g.add((uri, MALL["hasPortability"], Literal(label)))
        result["portability"] = label

    # 데이터 간극 마킹: 무게 또는 배터리 정보 누락 시
    if not specs.get("weight_kg") or not specs.get("battery_wh"):
        g.add((uri, MALL["isIncomplete"], Literal(True)))
        result["incomplete"] = True

    return result


def tag_spec_triples(g: Graph, uri, raw_attrs: dict[str, str]) -> int:
    """EAV 속성을 TBox 데이터 속성에 매핑하여 RDF 트리플로 변환합니다."""
    count = 0
    for key, val in raw_attrs.items():
        prop = SPEC_TO_RDF.get(key)
        if prop:
            g.add((uri, MALL[prop], Literal(val)))
            count += 1
    return count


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
        "products": 0, "categories": 0, "reviews": 0,
        "total_triples": len(g),
        "with_purpose": 0, "with_situation": 0,
        "with_price_range": 0, "with_portability": 0,
        "incomplete": 0,
        "issues": [],
    }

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

        # 시맨틱 레이어 통계
        if list(g.objects(product, mall["hasPurpose"])):
            stats["with_purpose"] += 1
        if list(g.objects(product, mall["hasSituation"])):
            stats["with_situation"] += 1
        if g.value(product, mall["hasPriceRange"]):
            stats["with_price_range"] += 1
        if g.value(product, mall["hasPortability"]):
            stats["with_portability"] += 1
        if g.value(product, mall["isIncomplete"]):
            stats["incomplete"] += 1

    for _ in g.subjects(RDF.type, mall["Category"]):
        stats["categories"] += 1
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


def tag_reviews(g: Graph, conn: sqlite3.Connection) -> int:
    """리뷰 개체를 생성합니다."""
    count = 0
    for review in conn.execute(REVIEW_QUERY).fetchall():
        review_uri = MALL[f"review/{review['id']}"]
        product_uri = MALL[f"product/{review['product_id']}"]
        g.add((review_uri, RDF.type, MALL["Review"]))
        g.add((review_uri, MALL["reviewOf"], product_uri))
        g.add((review_uri, MALL["hasRating"],
               Literal(review["rating"], datatype=XSD.integer)))
        if review["comment"]:
            g.add((review_uri, MALL["hasComment"], Literal(review["comment"])))
        count += 1
    return count


def load_attr_map(conn: sqlite3.Connection) -> dict[int, dict[str, str]]:
    """product_attributes를 product_id별 딕셔너리로 로드합니다."""
    attr_map: dict[int, dict[str, str]] = {}
    for row in conn.execute(ATTR_QUERY).fetchall():
        pid = row["product_id"]
        if pid not in attr_map:
            attr_map[pid] = {}
        attr_map[pid][row["attribute_name"]] = row["attribute_value"]
    return attr_map


def tag_products_with_context(g: Graph, conn: sqlite3.Connection) -> dict:
    """상품 태깅: 직접 매핑 + EAV 매핑 + 시맨틱 레이어(상황 추론)를 통합 실행합니다."""
    result = {
        "tagged": 0, "skipped": [], "suspicious": [],
        "spec_triples": 0, "context_stats": {
            "with_purpose": 0, "with_situation": 0,
            "with_price_range": 0, "with_portability": 0,
            "incomplete": 0,
        },
        "unmapped_attrs": set(),
    }

    attr_map = load_attr_map(conn)

    for row in conn.execute(PRODUCT_QUERY).fetchall():
        product_id = row["id"]

        # 태깅 전 검증
        errors = validate_product(row)
        if errors:
            result["skipped"].append((product_id, row["name"], errors))
            logger.warning(f"[SKIP] product/{product_id} ({row['name']}): {errors}")
            continue

        product_uri = MALL[f"product/{product_id}"]

        # ── 직접 매핑: rdf:type ──
        cat_name = row["cat_name"]
        if cat_name in CATEGORY_CLASS_MAP:
            g.add((product_uri, RDF.type, CATEGORY_CLASS_MAP[cat_name]))
        else:
            g.add((product_uri, RDF.type, MALL["Product"]))

        # ── 직접 매핑: 데이터 속성 ──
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

        # ── 직접 매핑: 카테고리 관계 ──
        cat_uri = MALL[f"category/{row['cat_id']}"]
        g.add((product_uri, MALL["belongsToCategory"], cat_uri))

        # 비정상 가격 마킹
        if row["price"] < SUSPICIOUS_PRICE_THRESHOLD:
            g.add((product_uri, RDFS.comment,
                   Literal(f"의심 가격: {row['price']}원 (임계값 {SUSPICIOUS_PRICE_THRESHOLD}원 미만)", lang="ko")))
            result["suspicious"].append((product_id, row["name"], row["price"]))

        # ── EAV → RDF 직접 매핑 (tag_spec_triples) ──
        raw_attrs = attr_map.get(product_id, {})
        spec_count = tag_spec_triples(g, product_uri, raw_attrs)
        result["spec_triples"] += spec_count

        # 미매핑 속성 수집
        for key in raw_attrs:
            if key not in SPEC_TO_RDF:
                result["unmapped_attrs"].add(key)

        # ── 시맨틱 레이어: 스펙 정규화 + 상황 추론 ──
        specs = normalize_attrs(raw_attrs)
        ctx = tag_context(g, product_uri, specs, row["price"])

        if ctx["purposes"]:
            result["context_stats"]["with_purpose"] += 1
        if ctx["situations"]:
            result["context_stats"]["with_situation"] += 1
        if ctx["price_range"]:
            result["context_stats"]["with_price_range"] += 1
        if ctx["portability"]:
            result["context_stats"]["with_portability"] += 1
        if ctx["incomplete"]:
            result["context_stats"]["incomplete"] += 1

        result["tagged"] += 1

    return result


# ──────────────────────────────────────────────
# SPARQL 검증 쿼리
# ──────────────────────────────────────────────
def run_sample_sparql(g: Graph):
    """시맨틱 레이어 태깅 결과를 SPARQL로 검증합니다."""

    # 쿼리 1: 프리미엄 제품
    q1 = """
    PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>
    SELECT ?name ?price ?priceRange
    WHERE {
        ?p mall:hasName ?name ;
           mall:hasPrice ?price ;
           mall:hasPriceRange ?priceRange .
        FILTER (?priceRange = "프리미엄")
    }
    ORDER BY DESC(?price)
    LIMIT 5
    """
    logger.info("\n=== SPARQL: 프리미엄 가격대 상품 TOP 5 ===")
    for row in g.query(q1):
        logger.info(f"  {row.name} | {row.price}원 | {row.priceRange}")

    # 쿼리 2: 게이밍 용도 + 휴대 가능
    q2 = """
    PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>
    SELECT ?name ?purpose ?portability
    WHERE {
        ?p mall:hasName ?name ;
           mall:hasPurpose ?purpose ;
           mall:hasPortability ?portability .
        FILTER (?purpose = "게이밍" && ?portability = "휴대 가능")
    }
    LIMIT 5
    """
    logger.info("\n=== SPARQL: 게이밍 + 휴대 가능 상품 ===")
    for row in g.query(q2):
        logger.info(f"  {row.name} | {row.purpose} | {row.portability}")

    # 쿼리 3: 출장용 제품
    q3 = """
    PREFIX mall: <https://fastcampus.co.kr/data_online_ontology2/>
    SELECT ?name ?situation ?priceRange
    WHERE {
        ?p mall:hasName ?name ;
           mall:hasSituation ?situation ;
           mall:hasPriceRange ?priceRange .
        FILTER (?situation = "출장")
    }
    LIMIT 5
    """
    logger.info("\n=== SPARQL: 출장용 상품 ===")
    for row in g.query(q3):
        logger.info(f"  {row.name} | {row.situation} | {row.priceRange}")


# ──────────────────────────────────────────────
# 메인 실행
# ──────────────────────────────────────────────
def main():
    logger.info("=" * 60)
    logger.info("tiny-mall-semantic-tagging-intermediate: ABox 생성 시작")
    logger.info("  시맨틱 레이어: 스펙 정규화 + 상황 추론 포함")
    logger.info("=" * 60)

    # 1. TBox 로드
    logger.info(f"\n[1/6] TBox 로드: {TBOX_PATH}")
    g = Graph()
    g.parse(str(TBOX_PATH), format="turtle")
    g.bind("mall", MALL)
    tbox_triples = len(g)
    logger.info(f"  TBox 트리플 수: {tbox_triples}")

    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        # 2. 카테고리 태깅
        logger.info("\n[2/6] 카테고리 태깅")
        cat_count = tag_categories(g, conn)
        logger.info(f"  카테고리 {cat_count}개 태깅 완료")

        # 3. 상품 태깅 (직접 매핑 + EAV + 시맨틱 레이어)
        logger.info("\n[3/6] 상품 태깅 (직접 매핑 + EAV + 시맨틱 레이어)")
        product_result = tag_products_with_context(g, conn)
        logger.info(f"  태깅 완료: {product_result['tagged']}건")
        logger.info(f"  건너뜀 (검증 실패): {len(product_result['skipped'])}건")
        logger.info(f"  의심 가격: {len(product_result['suspicious'])}건")
        logger.info(f"  EAV 스펙 트리플: {product_result['spec_triples']}건")
        cs = product_result["context_stats"]
        logger.info(f"  --- 시맨틱 레이어 통계 ---")
        logger.info(f"  용도(Purpose) 태깅: {cs['with_purpose']}건")
        logger.info(f"  상황(Situation) 태깅: {cs['with_situation']}건")
        logger.info(f"  가격대(PriceRange) 태깅: {cs['with_price_range']}건")
        logger.info(f"  휴대성(Portability) 태깅: {cs['with_portability']}건")
        logger.info(f"  데이터 간극(Incomplete): {cs['incomplete']}건")
        if product_result["unmapped_attrs"]:
            logger.warning(f"  미매핑 EAV 속성: {sorted(product_result['unmapped_attrs'])}")

        # 4. 리뷰 태깅
        logger.info("\n[4/6] 리뷰 태깅")
        review_count = tag_reviews(g, conn)
        logger.info(f"  리뷰 {review_count}건 태깅 완료")

    # 5. 검증
    logger.info("\n[5/6] 태깅 후 검증")
    stats = validate_graph(g, MALL)
    abox_triples = stats["total_triples"] - tbox_triples
    logger.info(f"  총 트리플 수: {stats['total_triples']} (TBox: {tbox_triples}, ABox: {abox_triples})")
    logger.info(f"  Product 개체: {stats['products']}개")
    logger.info(f"  Category 개체: {stats['categories']}개")
    logger.info(f"  Review 개체: {stats['reviews']}개")
    logger.info(f"  --- 시맨틱 레이어 검증 ---")
    logger.info(f"  hasPurpose 보유: {stats['with_purpose']}개")
    logger.info(f"  hasSituation 보유: {stats['with_situation']}개")
    logger.info(f"  hasPriceRange 보유: {stats['with_price_range']}개")
    logger.info(f"  hasPortability 보유: {stats['with_portability']}개")
    logger.info(f"  isIncomplete 마킹: {stats['incomplete']}개")
    if stats["issues"]:
        logger.warning(f"  검증 이슈 {len(stats['issues'])}건:")
        for issue in stats["issues"]:
            logger.warning(f"    - {issue}")
    else:
        logger.info("  검증 통과: 이슈 없음")

    # SPARQL 검증
    run_sample_sparql(g)

    # 6. 직렬화
    logger.info("\n[6/6] 직렬화")
    OUTPUT_DIR.mkdir(exist_ok=True)

    ttl_path = OUTPUT_DIR / "abox.ttl"
    g.serialize(str(ttl_path), format="turtle")
    logger.info(f"  출력: {ttl_path}")

    jsonld_path = OUTPUT_DIR / "abox.jsonld"
    g.serialize(str(jsonld_path), format="json-ld")
    logger.info(f"  출력: {jsonld_path}")

    # 건너뛴 상품 리포트
    if product_result["skipped"]:
        report_path = OUTPUT_DIR / "skipped_products.txt"
        with open(report_path, "w") as f:
            f.write("# 건너뛴 상품 목록 (검증 실패)\n\n")
            for pid, name, errors in product_result["skipped"]:
                f.write(f"product/{pid}: {name}\n")
                for err in errors:
                    f.write(f"  - {err}\n")
                f.write("\n")
        logger.info(f"  출력: {report_path}")

    logger.info("\nABox 생성 완료!")


if __name__ == "__main__":
    main()
