"""
데모 상품, 카테고리, 리뷰, SNS 링크 시드 데이터

이 모듈은 쇼핑몰 데모를 위한 초기 데이터를 정의하고,
데이터베이스에 삽입하는 함수를 제공합니다.

시드 데이터 구성:
- 4개 카테고리 (전자기기, 생활용품, 패션잡화, 건강/뷰티)
- 8개 상품 (각 카테고리에 2개 이상 배정, 다대다 매핑 포함)
- 상품별 2~3개 리뷰 (총 20개)
- 상품별 2~3개 SNS 링크 (총 20개)
- 3개 데모 주문 (완료 2건, 처리중 1건)
"""

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from utils.models import (
    Category,
    Order,
    OrderItem,
    Product,
    Review,
    SocialLink,
)


# ── 카테고리 시드 데이터 ───────────────────────────────────
# 쇼핑몰의 상품 분류 카테고리 목록
# 각 카테고리는 고유한 이름(name)과 설명(description)을 가짐
CATEGORIES = [
    {"name": "전자기기", "description": "스마트 기기 및 전자 액세서리"},
    {"name": "생활용품", "description": "일상생활에 필요한 실용 아이템"},
    {"name": "패션잡화", "description": "가방, 지갑, 액세서리 등"},
    {"name": "건강/뷰티", "description": "건강관리 및 뷰티 제품"},
]

# ── 상품 시드 데이터 ───────────────────────────────────────
# 각 상품은 이름, 설명, 가격, 이미지 URL, 소속 카테고리를 포함
# categories 필드는 다대다 관계로 매핑할 카테고리 이름 리스트
# 이미지는 picsum.photos의 seed 기반 URL로 일관된 데모 이미지 제공
PRODUCTS = [
    {
        "name": "무선 블루투스 이어폰",
        "description": "노이즈 캔슬링 기능이 탑재된 프리미엄 무선 이어폰. 최대 24시간 배터리, IPX5 방수 등급.",
        "price": 45000,
        "image_url": "https://picsum.photos/seed/earbuds/400/400",
        "categories": ["전자기기"],
    },
    {
        "name": "USB-C 고속 충전 케이블",
        "description": "100W PD 고속 충전 지원, 나일론 브레이드 소재로 내구성이 뛰어난 1.5m 케이블.",
        "price": 8900,
        "image_url": "https://picsum.photos/seed/cable/400/400",
        "categories": ["전자기기"],
    },
    {
        # 다대다 관계 예시: 전자기기이면서 동시에 생활용품
        "name": "스마트 LED 무드등",
        "description": "앱으로 제어하는 1600만 색상 무드등. 음악 싱크 모드 지원, 타이머 기능 내장.",
        "price": 32000,
        "image_url": "https://picsum.photos/seed/moodlight/400/400",
        "categories": ["전자기기", "생활용품"],
    },
    {
        "name": "에코 텀블러 500ml",
        "description": "이중 진공 단열 구조로 보온 12시간, 보냉 24시간 유지. BPA-free 스테인리스.",
        "price": 18500,
        "image_url": "https://picsum.photos/seed/tumbler/400/400",
        "categories": ["생활용품"],
    },
    {
        "name": "미니멀 크로스백",
        "description": "가벼운 나일론 소재 크로스백. 방수 코팅, 다수 수납공간, 분리형 스트랩.",
        "price": 29000,
        "image_url": "https://picsum.photos/seed/crossbag/400/400",
        "categories": ["패션잡화"],
    },
    {
        "name": "천연 핸드크림 세트",
        "description": "시어버터 베이스 핸드크림 3종 세트 (라벤더, 로즈, 유칼립투스). 무파라벤, 비건 인증.",
        "price": 15000,
        "image_url": "https://picsum.photos/seed/handcream/400/400",
        "categories": ["건강/뷰티"],
    },
    {
        # 다대다 관계 예시: 전자기기이면서 동시에 생활용품
        "name": "접이식 노트북 거치대",
        "description": "알루미늄 합금 소재, 6단계 각도 조절. 11~17인치 노트북 호환, 휴대용 파우치 포함.",
        "price": 25000,
        "image_url": "https://picsum.photos/seed/stand/400/400",
        "categories": ["전자기기", "생활용품"],
    },
    {
        # 다대다 관계 예시: 생활용품이면서 동시에 건강/뷰티
        "name": "아로마 디퓨저",
        "description": "초음파 가습 겸용 디퓨저. 200ml 용량, 7색 무드등, 자동 전원 차단 기능.",
        "price": 22000,
        "image_url": "https://picsum.photos/seed/diffuser/400/400",
        "categories": ["생활용품", "건강/뷰티"],
    },
]

# ── 리뷰 시드 데이터 ───────────────────────────────────────
# 상품 이름을 키로 하여 해당 상품의 리뷰 목록을 매핑
# rating: 1~5 사이의 별점, comment: 리뷰 내용
# seed_database()에서 상품 이름으로 Product 객체를 찾아 연결
REVIEWS = {
    "무선 블루투스 이어폰": [
        {"rating": 5, "comment": "음질이 정말 좋아요! 노이즈 캔슬링도 훌륭합니다."},
        {"rating": 4, "comment": "배터리가 오래가서 좋아요. 통화 품질도 괜찮습니다."},
        {"rating": 5, "comment": "가격 대비 최고의 이어폰이에요. 운동할 때도 안 빠져요."},
    ],
    "USB-C 고속 충전 케이블": [
        {"rating": 5, "comment": "충전 속도가 확실히 빨라요. 내구성도 좋습니다."},
        {"rating": 4, "comment": "길이가 적당하고 꼬임이 없어서 좋아요."},
    ],
    "스마트 LED 무드등": [
        {"rating": 4, "comment": "앱 연동이 편리해요. 색상 변경이 자유로워서 좋습니다."},
        {"rating": 5, "comment": "방 분위기가 확 달라졌어요! 음악 싱크가 재밌어요."},
        {"rating": 3, "comment": "예쁘긴 한데 앱이 가끔 끊겨요. 업데이트 희망합니다."},
    ],
    "에코 텀블러 500ml": [
        {"rating": 5, "comment": "보온력 최고! 아침에 넣은 커피가 점심까지 따뜻해요."},
        {"rating": 4, "comment": "디자인이 깔끔하고 가벼워요. 세척도 쉽습니다."},
    ],
    "미니멀 크로스백": [
        {"rating": 4, "comment": "가볍고 수납공간이 넉넉해요. 데일리로 딱이에요."},
        {"rating": 5, "comment": "비 올 때도 걱정 없어요. 방수 코팅이 잘 되어있습니다."},
        {"rating": 4, "comment": "심플한 디자인이라 어떤 옷이든 잘 어울려요."},
    ],
    "천연 핸드크림 세트": [
        {"rating": 5, "comment": "향이 은은하고 보습력이 좋아요. 선물용으로도 좋습니다."},
        {"rating": 4, "comment": "라벤더 향이 특히 좋아요. 잠들기 전에 바르면 편안해져요."},
    ],
    "접이식 노트북 거치대": [
        {"rating": 5, "comment": "목 아프던 게 확 줄었어요. 각도 조절이 편리합니다."},
        {"rating": 4, "comment": "가볍고 튼튼해요. 카페에서 작업할 때 꼭 챙겨갑니다."},
    ],
    "아로마 디퓨저": [
        {"rating": 4, "comment": "무드등 기능이 예뻐요. 가습 효과도 있어서 일석이조!"},
        {"rating": 5, "comment": "잠들기 전 라벤더 오일 넣고 틀어놓으면 숙면에 도움돼요."},
        {"rating": 4, "comment": "소음이 거의 없고 디자인이 인테리어에 잘 어울려요."},
    ],
}

# ── SNS 링크 시드 데이터 ───────────────────────────────────
# 상품 이름을 키로 하여 해당 상품의 SNS 채널 목록을 매핑
# platform: SNS 플랫폼 이름 (config.py의 SNS_ICONS 키와 일치해야 함)
# url: 해당 SNS 게시물/채널 URL
SOCIAL_LINKS = {
    "무선 블루투스 이어폰": [
        {"platform": "instagram", "url": "https://instagram.com/p/earbuds_review"},
        {"platform": "youtube", "url": "https://youtube.com/watch?v=earbuds_unbox"},
        {"platform": "tiktok", "url": "https://tiktok.com/@gadget/earbuds"},
    ],
    "USB-C 고속 충전 케이블": [
        {"platform": "youtube", "url": "https://youtube.com/watch?v=cable_test"},
        {"platform": "blog", "url": "https://blog.example.com/usbc-cable-review"},
    ],
    "스마트 LED 무드등": [
        {"platform": "instagram", "url": "https://instagram.com/p/moodlight_setup"},
        {"platform": "tiktok", "url": "https://tiktok.com/@interior/moodlight"},
        {"platform": "youtube", "url": "https://youtube.com/watch?v=led_review"},
    ],
    "에코 텀블러 500ml": [
        {"platform": "instagram", "url": "https://instagram.com/p/eco_tumbler"},
        {"platform": "blog", "url": "https://blog.example.com/tumbler-comparison"},
    ],
    "미니멀 크로스백": [
        {"platform": "instagram", "url": "https://instagram.com/p/minimal_bag"},
        {"platform": "tiktok", "url": "https://tiktok.com/@fashion/crossbag"},
    ],
    "천연 핸드크림 세트": [
        {"platform": "instagram", "url": "https://instagram.com/p/handcream_set"},
        {"platform": "youtube", "url": "https://youtube.com/watch?v=cream_review"},
        {"platform": "blog", "url": "https://blog.example.com/vegan-handcream"},
    ],
    "접이식 노트북 거치대": [
        {"platform": "youtube", "url": "https://youtube.com/watch?v=stand_setup"},
        {"platform": "tiktok", "url": "https://tiktok.com/@worksetup/stand"},
    ],
    "아로마 디퓨저": [
        {"platform": "instagram", "url": "https://instagram.com/p/aroma_diffuser"},
        {"platform": "tiktok", "url": "https://tiktok.com/@homevibe/diffuser"},
        {"platform": "youtube", "url": "https://youtube.com/watch?v=diffuser_review"},
    ],
}


# ── 시드 함수 ──────────────────────────────────────────────

def seed_database(session: Session) -> bool:
    """
    데이터베이스가 비어있을 때만 시드 데이터를 삽입한다.

    멱등성(idempotent) 보장: products 테이블에 데이터가 이미 존재하면
    시드를 건너뛰고 False를 반환합니다. 앱 시작 시 매번 호출해도 안전합니다.

    삽입 순서:
        1. 카테고리 → 2. 상품(+카테고리 매핑) → 3. 리뷰 → 4. SNS 링크 → 5. 주문

    Args:
        session: SQLAlchemy 데이터베이스 세션 객체

    Returns:
        True: 시드 데이터가 성공적으로 삽입됨
        False: 데이터가 이미 존재하여 삽입을 건너뜀
    """
    # 이미 상품 데이터가 있으면 중복 삽입 방지
    if session.query(Product).first() is not None:
        return False

    now = datetime.utcnow()

    # ── 1단계: 카테고리 생성 ────────────────────────────────
    # 카테고리를 먼저 생성하고, 이름→객체 맵을 만들어서
    # 이후 상품-카테고리 매핑에 사용
    category_map: dict[str, Category] = {}
    for cat_data in CATEGORIES:
        cat = Category(name=cat_data["name"], description=cat_data["description"])
        session.add(cat)
        category_map[cat_data["name"]] = cat

    # flush()로 DB에 보내서 카테고리 ID를 확보 (commit은 아직 안 함)
    session.flush()

    # ── 2단계: 상품 생성 및 카테고리 다대다 매핑 ───────────────
    # 상품 생성 후 categories 관계를 통해 카테고리를 연결
    # SQLAlchemy의 relationship이 product_categories 조인 테이블을 자동 관리
    product_map: dict[str, Product] = {}
    for prod_data in PRODUCTS:
        product = Product(
            name=prod_data["name"],
            description=prod_data["description"],
            price=prod_data["price"],
            image_url=prod_data["image_url"],
        )
        # 해당 상품이 속하는 카테고리를 다대다 관계로 연결
        for cat_name in prod_data["categories"]:
            product.categories.append(category_map[cat_name])
        session.add(product)
        product_map[prod_data["name"]] = product

    # flush()로 상품 ID 확보 (리뷰, SNS 링크에서 product_id로 참조)
    session.flush()

    # ── 3단계: 리뷰 생성 ───────────────────────────────────
    # 각 상품에 2~3개의 리뷰를 생성
    # created_at을 3일 간격으로 설정하여 시간순 정렬 테스트 가능
    for product_name, reviews in REVIEWS.items():
        product = product_map[product_name]
        for i, review_data in enumerate(reviews):
            review = Review(
                product_id=product.id,
                rating=review_data["rating"],
                comment=review_data["comment"],
                # 리뷰마다 3일 간격으로 작성일을 다르게 설정 (데모용)
                created_at=now - timedelta(days=30 - i * 3),
            )
            session.add(review)

    # ── 4단계: SNS 링크 생성 ───────────────────────────────
    # 각 상품에 2~3개의 소셜 미디어 링크를 연결
    for product_name, links in SOCIAL_LINKS.items():
        product = product_map[product_name]
        for link_data in links:
            link = SocialLink(
                product_id=product.id,
                platform=link_data["platform"],
                url=link_data["url"],
            )
            session.add(link)

    # ── 5단계: 데모 주문 생성 ──────────────────────────────
    # 주문 관리 페이지 테스트를 위한 샘플 주문 데이터
    # 완료 2건 + 처리중 1건으로 다양한 상태를 확인 가능
    products_list = list(product_map.values())
    demo_orders = [
        {
            "order_date": now - timedelta(days=5),   # 5일 전 주문
            "status": "completed",                    # 배송 완료
            "items": [(products_list[0], 1), (products_list[1], 2)],  # 이어폰 1개 + 케이블 2개
        },
        {
            "order_date": now - timedelta(days=2),   # 2일 전 주문
            "status": "completed",                    # 배송 완료
            "items": [(products_list[3], 1), (products_list[5], 1)],  # 텀블러 1개 + 핸드크림 1개
        },
        {
            "order_date": now - timedelta(days=1),   # 1일 전 주문
            "status": "pending",                      # 처리 대기중
            "items": [(products_list[2], 1)],         # 무드등 1개
        },
    ]

    for order_data in demo_orders:
        # 주문 총액 계산: 각 상품 가격 × 수량의 합
        total = sum(p.price * qty for p, qty in order_data["items"])
        order = Order(
            order_date=order_data["order_date"],
            total_price=total,
            status=order_data["status"],
        )
        session.add(order)
        # flush()로 주문 ID 확보 (order_items에서 order_id로 참조)
        session.flush()

        # 주문 항목(order_items) 생성 - 주문 당시의 가격을 기록
        for product, qty in order_data["items"]:
            item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=qty,
                price=product.price,  # 주문 시점의 가격 스냅샷
            )
            session.add(item)

    # 모든 데이터를 한 번에 커밋 (트랜잭션 보장)
    session.commit()
    return True
