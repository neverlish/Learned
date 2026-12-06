#!/usr/bin/env python3
"""tiny-mall ETL - SearXNG 검색 후 Ollama LLM으로 정제하여 tiny-mall DB에 등록"""

import json
import re
import sqlite3
import sys
import time
import random
from datetime import datetime
from typing import Optional
from pathlib import Path

import requests

try:
    import ollama as ollama_client
    _OLLAMA_AVAILABLE = True
except ImportError:
    _OLLAMA_AVAILABLE = False

try:
    from bs4 import BeautifulSoup
    _BS4_AVAILABLE = True
except ImportError:
    _BS4_AVAILABLE = False


# 설정
SEARXNG_URL = "http://localhost:8888"
OLLAMA_MODEL = "qwen2.5:3b"
DB_PATH = Path(__file__).parent.parent / "tiny-mall" / "db" / "tiny_mall.db"

# 고정 카테고리 목록
VALID_CATEGORIES = ["전자제품", "노트북", "태블릿", "데스크탑", "주변기기", "기타"]

# 카테고리별 속성 수집 가이드
CATEGORY_ATTRIBUTE_GUIDE = {
    "전자제품": {
        "description": "스마트폰, TV, 카메라 등 일반 전자제품",
        "attributes": ["화면크기", "프로세서", "메모리", "저장공간", "배터리", "카메라", "OS", "해상도", "무게", "색상", "연결방식", "출시연도"],
    },
    "노트북": {
        "description": "휴대용 노트북 컴퓨터",
        "attributes": ["CPU", "메모리", "저장공간", "화면크기", "해상도", "무게", "배터리", "OS", "그래픽카드", "포트", "색상", "출시연도"],
    },
    "태블릿": {
        "description": "태블릿 PC",
        "attributes": ["화면크기", "프로세서", "메모리", "저장공간", "무게", "배터리", "OS", "카메라", "해상도", "연결방식", "색상", "출시연도"],
    },
    "데스크탑": {
        "description": "데스크탑 컴퓨터 및 PC",
        "attributes": ["CPU", "메모리", "저장공간", "그래픽카드", "전원", "OS", "폼팩터", "메인보드", "쿨러", "포트", "색상", "출시연도"],
    },
    "주변기기": {
        "description": "키보드, 마우스, 모니터, 헤드셋 등 컴퓨터 주변기기",
        "attributes": ["연결방식", "무게", "색상", "크기", "호환성", "해상도", "주사율", "배터리", "소음", "소재", "출시연도"],
    },
    "기타": {
        "description": "위 카테고리에 속하지 않는 기타 상품",
        "attributes": ["크기", "무게", "색상", "소재", "용량", "사용방법", "특징"],
    },
}


# ------------------------------------------------------------------
# DB 헬퍼 함수
# ------------------------------------------------------------------

def _get_product_by_name(con: sqlite3.Connection, name: str) -> "int | None":
    """제품명으로 기존 제품 조회. 있으면 ID 반환, 없으면 None 반환."""
    row = con.execute("SELECT id FROM products WHERE name = ?", (name,)).fetchone()
    return row[0] if row else None


# ------------------------------------------------------------------
# TinyMallETL - 검색 / LLM 정제 / DB 등록
# ------------------------------------------------------------------

class TinyMallETL:
    def __init__(
        self,
        searxng_url: str = SEARXNG_URL,
        db_path: Path = DB_PATH,
        ollama_model: str = OLLAMA_MODEL,
    ):
        self.searxng_url = searxng_url
        self.db_path = db_path
        self.ollama_model = ollama_model
        self.valid_categories = VALID_CATEGORIES
        # 이미지 블랙리스트
        self.image_blacklist = {
            "https://images.samsung.com/kdp/st/1/17875ef3-e132-4a7e-abfb-2622dd6c8a9c.jpg",
            "https://namu.wiki/skins/espejo/e52c3a71b2aba22408c3.png",
        }

    # ── Category Management ──────────────────────────────────────────

    def _build_category_guide(self) -> str:
        """카테고리별 속성 수집 가이드 텍스트 생성"""
        lines = []
        for cat, info in CATEGORY_ATTRIBUTE_GUIDE.items():
            attrs = ", ".join(info["attributes"])
            lines.append(f"   - {cat} ({info['description']}): {attrs}")
        return "\n".join(lines)

    # ── Search ───────────────────────────────────────────────────

    def search_product(self, query: str, n: int = 10, category: str = "general") -> list[dict]:
        """SearXNG 검색 (상위 n개)

        category 옵션:
        - "general": 일반 검색 (기본값)
        - "images": 이미지 검색
        """
        # 랜덤 딜레이 추가 (0.5~2초)
        delay = random.uniform(2.0, 5.0)
        time.sleep(delay)

        try:
            params = {"q": query, "format": "json", "language": "ko"}
            if category == "images":
                params["category"] = "images"

            resp = requests.get(
                f"{self.searxng_url}/search",
                params=params,
                timeout=10,
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])[:n]

            # 디버깅: 검색 결과 상황 출력
            if not results:
                if category == "images":
                    print(f"      ⚠️  이미지 검색 결과 없음 (쿼리: {query})")
                    print(f"      💡 SearXNG에서 'category=images' 미지원일 수 있음. 일반 검색으로 재시도...")
                    # 이미지 검색이 실패하면 일반 검색으로 재시도
                    params.pop("category", None)
                    resp = requests.get(
                        f"{self.searxng_url}/search",
                        params=params,
                        timeout=10,
                    )
                    resp.raise_for_status()
                    results = resp.json().get("results", [])[:n]

            return results
        except requests.exceptions.ConnectionError:
            print(f"\n⚠️  SearXNG 서버에 연결할 수 없습니다. ({self.searxng_url})")
            return []
        except Exception as e:
            print(f"\n⚠️  검색 오류: {e}")
            import traceback
            traceback.print_exc()
            return []

    # ── Spec Extraction ───────────────────────────────────────────

    def extract_specs(self, text: str) -> dict:
        """텍스트에서 스펙 패턴 추출 (정규식 기반)"""
        patterns = {
            "화면크기":  [r"\d+\.?\d*\s*인치", r"\d+\.?\d*[-\s]?inch"],
            "프로세서":  [r"M[1-4](?:\s*(?:Pro|Max|Ultra))?", r"A\d+(?:\s*Bionic)?", r"Snapdragon\s*\d+\s*\w*"],
            "메모리":    [r"\d+\s*GB\s*(?:RAM|메모리|LPDDR\w*)", r"RAM\s*\d+\s*GB"],
            "저장공간":  [r"\d+\s*(?:GB|TB)\s*(?:SSD|저장|eMMC|UFS|NVMe)"],
            "배터리":    [r"\d+\s*시간\s*(?:배터리|사용)?", r"\d+\s*hours?\s*battery", r"\d+\s*mAh"],
            "무게":      [r"\d+\s*g(?:ram)?(?=\s|$|\b)", r"무게\s*[:：]\s*\d+\s*g"],
            "카메라":    [r"\d+\s*MP\s*(?:카메라|camera)?", r"\d+\s*메가픽셀"],
            "해상도":    [r"\d+\s*×?\s*\d+\s*(?:해상도|resolution)?", r"\d+p\s*(?:해상도)?"],
            "OS":        [r"(?:Windows|macOS|iOS|Android|Linux)\s*\d+", r"(?:iOS|Android)\s*\d+"],
            "가격대":    [r"[\d,]+\s*(?:원|₩)", r"\$\s*[\d,]+"],
        }
        specs = {}
        for spec_name, pats in patterns.items():
            for pat in pats:
                m = re.search(pat, text, re.IGNORECASE)
                if m:
                    specs[spec_name] = m.group(0).strip()
                    break
        return specs

    # ── Image Validation ─────────────────────────────────────────

    def _is_image_blacklisted(self, img_url: str) -> bool:
        """이미지 URL이 블랙리스트에 있는지 확인"""
        return img_url in self.image_blacklist

    def _is_image_valid(self, img_url: str) -> bool:
        """이미지 URL이 유효한지 HEAD 요청으로 확인 (타임아웃 2초)"""
        if not img_url:
            return False

        # 랜덤 딜레이 추가 (0.5~2초)
        delay = random.uniform(2.0, 5.0)
        time.sleep(delay)

        try:
            resp = requests.head(
                img_url,
                timeout=2,
                headers={"User-Agent": "Mozilla/5.0 (compatible; TinyMallBot/1.0)"},
                allow_redirects=True,
            )
            # 200-299 범위의 상태 코드면 유효한 이미지
            return 200 <= resp.status_code < 300
        except Exception:
            # 요청 실패 시 유효하지 않은 것으로 간주
            return False

    def fetch_og_metadata(self, url: str) -> dict:
        """URL에서 이미지 및 설명 메타태그 추출 (타임아웃 2초)

        우선순위: og:image > twitter:image > image > 첫 번째 img 태그
        """
        if not url or not _BS4_AVAILABLE:
            return {}

        # 랜덤 딜레이 추가 (0.5~2초)
        delay = random.uniform(2.0, 5.0)
        time.sleep(delay)

        try:
            resp = requests.get(
                url,
                timeout=2,
                headers={"User-Agent": "Mozilla/5.0 (compatible; TinyMallBot/1.0)"},
                allow_redirects=True,
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")
            meta = {}

            # 이미지 메타태그 확인
            og_image = soup.find("meta", property="og:image")
            if og_image and og_image.get("content"):
                img_url = og_image["content"].strip()
                if img_url and not self._is_image_blacklisted(img_url) and self._is_image_valid(img_url):
                    meta["image_url"] = img_url

            if "image_url" not in meta:
                twitter_image = soup.find("meta", attrs={"name": "twitter:image"})
                if twitter_image and twitter_image.get("content"):
                    img_url = twitter_image["content"].strip()
                    if img_url and not self._is_image_blacklisted(img_url) and self._is_image_valid(img_url):
                        meta["image_url"] = img_url

            if "image_url" not in meta:
                img_tag = soup.find("meta", attrs={"name": "image"})
                if img_tag and img_tag.get("content"):
                    img_url = img_tag["content"].strip()
                    if img_url and not self._is_image_blacklisted(img_url) and self._is_image_valid(img_url):
                        meta["image_url"] = img_url

            # 마지막 수단: 첫 번째 img 태그 찾기 (src가 있고 placeholder/icon이 아닌 것)
            if "image_url" not in meta:
                for img in soup.find_all("img", limit=10):
                    src = img.get("src", "").strip()
                    if src and ("http" in src or src.startswith("/")):
                        # placeholder/icon 제외
                        if not any(x in src.lower() for x in ["placeholder", "icon", "logo", "spinner", "loading"]):
                            # 절대 URL로 변환
                            if src.startswith("/"):
                                from urllib.parse import urljoin
                                src = urljoin(url, src)
                            # 블랙리스트 및 유효성 확인
                            if not self._is_image_blacklisted(src) and self._is_image_valid(src):
                                meta["image_url"] = src
                                break

            # 설명 추출
            og_desc = soup.find("meta", property="og:description")
            if og_desc and og_desc.get("content"):
                meta["og_description"] = og_desc["content"]
            else:
                twitter_desc = soup.find("meta", attrs={"name": "twitter:description"})
                if twitter_desc and twitter_desc.get("content"):
                    meta["og_description"] = twitter_desc["content"]

            return meta
        except Exception as e:
            return {}

    # ── Price Extraction ──────────────────────────────────────────

    def _extract_price(self, text: str) -> int:
        """텍스트에서 가격 정보 추출

        지원 형식:
        - "₩123,456" 또는 "₩123456"
        - "123,456원" 또는 "123456원"
        """
        patterns = [
            r"₩\s*([\d,]+)",       # ₩123,456 형식
            r"([\d,]+)\s*원",      # 123,456원 형식
        ]
        for pat in patterns:
            m = re.search(pat, text)
            if m:
                raw = m.group(1).replace(",", "")
                try:
                    return int(raw)
                except ValueError:
                    continue
        return 0

    def _extract_price_from_llm(self, query: str, search_results: list[dict]) -> int:
        """Ollama LLM에게 검색 결과에서 가격 추출 요청"""
        results_text = ""
        for i, r in enumerate(search_results[:3], 1):
            title = r.get("title", "")
            content = r.get("content", "")
            results_text += f"{i}. {title}\n   {content}\n\n"

        prompt = f"""다음은 "{query}" 상품의 웹 검색 결과입니다.

{results_text}
위 검색 결과에서 상품의 가격을 찾아주세요.
가격만 숫자로 반환하세요 (예: 49900, 1299000).
가격을 찾을 수 없으면 0을 반환하세요.
"""

        try:
            response = ollama_client.chat(
                model=self.ollama_model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.1},
            )
            raw = response["message"]["content"].strip()
            numbers = re.findall(r'\d+', raw)
            if numbers:
                price = int(numbers[-1])
                if price > 100:  # 타당성 검사 (최소 100원)
                    return price
        except Exception as e:
            print(f"   ⚠️  LLM 가격 추출 실패: {e}")

        return 0

    # ── Ollama Refinement ─────────────────────────────────────────

    def update_product_image(self, product_name: str) -> bool:
        """기존 상품의 이미지 검색 및 업데이트"""

        # 1. 상품명으로 제품 조회
        try:
            con = sqlite3.connect(self.db_path)
            product_id = _get_product_by_name(con, product_name)
            con.close()

            if not product_id:
                print(f"❌ '{product_name}' 상품을 찾을 수 없습니다.")
                return False
        except Exception as e:
            print(f"❌ 상품 조회 실패: {e}")
            return False

        # 2. 이미지 검색
        print(f"\n🖼️  '{product_name}' 이미지 검색 중...")
        image_search_results = self.search_product(product_name, n=5, category="images")

        recommended_image = ""
        if image_search_results:
            for i, result in enumerate(image_search_results[:5]):
                url = result.get("url", "")
                if not url:
                    continue
                og_metadata = self.fetch_og_metadata(url)
                if og_metadata.get("image_url"):
                    recommended_image = og_metadata["image_url"]
                    print(f"   ✅ 이미지 검색 결과 #{i+1}에서 이미지 발견")
                    break
                else:
                    print(f"   ⚠️  이미지 검색 결과 #{i+1}: og:image 찾지 못함")

        # 3. 이미지 URL 업데이트
        if recommended_image:
            try:
                con = sqlite3.connect(self.db_path)
                con.execute(
                    "UPDATE products SET image_url = ?, updated_at = ? WHERE id = ?",
                    (recommended_image, datetime.now().isoformat(), product_id),
                )
                con.commit()
                con.close()
                print(f"   ✅ 이미지 업데이트 완료")
                print(f"   📸 {recommended_image[:70]}...")
                return True
            except Exception as e:
                print(f"❌ 이미지 업데이트 실패: {e}")
                return False
        else:
            print(f"   ⚠️  이미지를 찾을 수 없습니다.")
            return False

    def refine_with_ollama(self, query: str, results: list[dict], search_image: bool = False) -> dict:
        """검색 결과 + 가격 검색 결과를 Ollama LLM에 전달하여 구조화된 상품 정보 반환

        search_image: 이미지 검색 포함 여부 (기본: False, --with-images 옵션 시 True)
        """
        # 이미지 정보 추출 (별도 검색으로만)
        image_info = ""
        recommended_image = ""

        if search_image:
            print("   🖼️  이미지 검색 중...")
            image_search_results = self.search_product(query, n=5, category="images")
            for i, result in enumerate(image_search_results[:5]):
                url = result.get("url", "")
                if not url:
                    continue
                og_metadata = self.fetch_og_metadata(url)
                if og_metadata.get("image_url"):
                    recommended_image = og_metadata["image_url"]
                    print(f"      ✅ 이미지 검색 결과 #{i+1}에서 이미지 발견")
                    break
                else:
                    print(f"      ⚠️  이미지 검색 결과 #{i+1}: og:image 찾지 못함")

            if recommended_image:
                image_info = f"\n## 추천 이미지 URL\n{recommended_image}\n"
            else:
                print(f"      ⚠️  이미지 검색에서 이미지를 찾지 못했습니다.")
        else:
            print("   🖼️  이미지 검색 스킵 (--with-images 옵션으로 포함 가능)")

        fallback = {
            "name": query,
            "category": self.valid_categories[0] if self.valid_categories else "기타",
            "description": results[0].get("content", query) if results else query,
            "price": 0,
            "image_url": image_info.split("\n")[2] if image_info else "",
            "attributes": {},
        }

        if not _OLLAMA_AVAILABLE:
            print("\n⚠️  ollama 라이브러리가 설치되지 않았습니다. (pip install ollama)")
            return fallback

        if not results:
            return fallback

        # 기본 검색 결과 (최대 5개)
        snippets = []
        for i, r in enumerate(results[:5], 1):
            title = r.get("title", "")
            content = r.get("content", "")
            snippets.append(f"{i}. 제목: {title}\n   내용: {content}")

        search_text = "\n".join(snippets)

        # 가격 정보 별도 검색 (2단계)
        print("   💰 가격 정보 검색 중...")
        price_results = self.search_product(f"{query} 가격", n=5)
        price_snippets = []
        for i, r in enumerate(price_results[:5], 1):
            title = r.get("title", "")
            content = r.get("content", "")
            price_snippets.append(f"{i}. {title}\n   {content}")

        price_text = "\n".join(price_snippets) if price_snippets else ""

        # 첫 번째 검색 결과에서 가격 추출 시도
        first_price = self._extract_price(price_text) if price_text else 0

        if first_price == 0:
            print(f"   🤖 LLM에게 가격 추출 요청...")
            llm_price = self._extract_price_from_llm(query, price_results)
            if llm_price > 0:
                print(f"   ✅ LLM이 가격 {llm_price}원 발견")
                first_price = llm_price
            else:
                print(f"   ⚠️  LLM도 가격을 찾지 못함 (기본값: 0원)")
        else:
            print(f"   ✅ 가격 {first_price}원 발견")

        if not price_text:
            price_text = "가격 정보 없음"

        # 스펙 정보 별도 검색
        print("   ⚙️  스펙 정보 검색 중...")
        spec_results = self.search_product(f"{query} 스펙", n=5)
        spec_snippets = []
        for i, r in enumerate(spec_results[:5], 1):
            title = r.get("title", "")
            content = r.get("content", "")
            spec_snippets.append(f"{i}. {title}\n   {content}")

        spec_text = "\n".join(spec_snippets) if spec_snippets else "스펙 정보 없음"

        # 전체 텍스트에서 정규식 기반 스펙 추출
        all_text = " ".join(
            r.get("title", "") + " " + r.get("content", "")
            for r in results + price_results + spec_results
        )
        auto_extracted_specs = self.extract_specs(all_text)

        categories_str = ", ".join(self.valid_categories)
        category_guide = self._build_category_guide()

        prompt = f"""다음은 "{query}" 상품에 대한 웹 검색 결과입니다.

## 기본 검색 결과
{search_text}

## 가격 정보 검색 결과
{price_text}

## 스펙 정보 검색 결과
{spec_text}{image_info}
위 모든 정보를 바탕으로 상품 정보를 아래 JSON 형식으로만 응답하세요. 다른 텍스트 없이 JSON만 출력하세요.

지시사항:
1. 카테고리는 반드시 다음 6가지 중 하나만 선택하세요: {categories_str}
2. 가격은 가격 정보 검색 결과에서 최우선으로 추출하세요. (정수, KRW 기준)
3. image_url 입력:
   - 추천 이미지 URL이 있을 경우: 그것을 반드시 사용하세요 (이미지 직접 링크)
   - 추천 이미지 URL이 없는 경우: 빈 문자열 "" 을 사용하세요
   - 웹 페이지 URL은 사용하지 마세요 (이미지가 아니므로)
   - 예: "https://example.com/image.jpg" (O) vs "https://example.com/product" (X)
4. description은 2~3문장의 상품 설명입니다.
5. attributes는 카테고리에 맞는 속성을 10~15개 수집하세요.
   - 값은 반드시 구체적인 데이터로 작성하세요 (예: "6.1인치", "Apple A17 Pro", "12GB RAM", "48MP")
   - 불분명한 경우 해당 속성은 생략하세요 (빈 값이나 "미확인" 금지)
   - 카테고리별 수집 대상 속성 가이드:
{category_guide}

{{
  "name": "정확한 상품명",
  "category": "위의 6가지 카테고리 중 하나",
  "description": "상품에 대한 2~3문장 설명",
  "price": 가격(KRW 정수, 모를 경우 0),
  "image_url": "대표 이미지 URL 또는 빈 문자열",
  "attributes": {{
    "속성1": "구체적인값1",
    "속성2": "구체적인값2",
    "속성3": "구체적인값3"
  }}
}}"""

        try:
            response = ollama_client.chat(
                model=self.ollama_model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.1},
            )
            raw = response["message"]["content"].strip()
            print(f"\n   📝 LLM 응답 JSON:\n{raw[:500]}{'...' if len(raw) > 500 else ''}")
            result = self._parse_json_response(raw, fallback)
            attrs = result.get("attributes", {})
            if not attrs:
                print("   ⚠️  경고: 속성이 빈 딕셔너리입니다. LLM이 속성을 추출하지 못했습니다.")
            else:
                attr_count = len(attrs)
                print(f"   ✅ 속성 {attr_count}개 추출")
                if attr_count < 10:
                    print(f"   ⚠️  경고: 속성이 {attr_count}개로 너무 적습니다 (권장: 10~15개). LLM 응답을 확인하세요.")
                elif attr_count > 15:
                    print(f"   ⚠️  경고: 속성이 {attr_count}개로 너무 많습니다 (권장: 10~15개). LLM 응답을 확인하세요.")
            return result
        except Exception as e:
            err_str = str(e)
            if "Connection" in err_str or "connect" in err_str.lower():
                print(f"\n⚠️  Ollama 서버에 연결할 수 없습니다. (localhost:11434)")
            else:
                print(f"\n⚠️  Ollama 오류: {e}")
            return fallback

    def _parse_json_response(self, raw: str, fallback: dict) -> dict:
        """LLM 응답에서 JSON 파싱 (코드 펜스 처리 포함)"""
        # 코드 펜스 제거
        clean = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`").strip()

        # 중괄호 블록 추출
        m = re.search(r"\{.*\}", clean, re.DOTALL)
        if m:
            clean = m.group(0)

        try:
            data = json.loads(clean)
        except json.JSONDecodeError:
            print(f"\n⚠️  Ollama 응답 JSON 파싱 실패. 기본값 사용.")
            return fallback

        # 필수 필드 보완
        category = str(data.get("category") or fallback["category"]).strip()

        # 카테고리 유효성 검사: DB에 존재하는 카테고리만 허용
        if category not in self.valid_categories:
            print(f"⚠️  카테고리 '{category}'은(는) 유효하지 않습니다. '{fallback['category']}'로 설정합니다.")
            category = fallback["category"]

        # image_url 강화 처리 - 빈 문자열도 허용
        image_url = str(data.get("image_url") or "").strip()
        if image_url.lower() in ["none", "null", "undefined"]:
            image_url = ""

        # 속성값 검증: None이나 빈 문자열 제외
        raw_attributes = data.get("attributes") if isinstance(data.get("attributes"), dict) else {}
        attributes = {
            k: v for k, v in raw_attributes.items()
            if v is not None and str(v).strip() != ""
        }

        result = {
            "name": str(data.get("name") or fallback["name"]),
            "category": category,
            "description": str(data.get("description") or fallback["description"]),
            "price": int(data.get("price") or 0),
            "image_url": image_url,
            "attributes": attributes,
        }
        return result

    # ── DB Operations ────────────────────────────────────────────

    def _get_or_create_category_id(self, con: sqlite3.Connection, name: str) -> int:
        """카테고리명으로 ID를 조회하거나 없으면 생성"""
        row = con.execute("SELECT id FROM categories WHERE name = ?", (name,)).fetchone()
        if row:
            return row[0]
        cur = con.execute(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            (name, f"{name} 카테고리"),
        )
        return cur.lastrowid

    def insert_product(self, product_info: dict, update_mode: bool = False) -> Optional[int]:
        """상품 등록 또는 업데이트 (스펙 정보 포함)

        update_mode=False (기본): 항상 새로 등록
        update_mode=True: 기존 제품이 있으면 업데이트, 없으면 신규 등록
        """
        try:
            con = sqlite3.connect(self.db_path)
            now = datetime.now().isoformat()

            existing_id = _get_product_by_name(con, product_info["name"]) if update_mode else None

            if existing_id is not None:
                # 업데이트 모드: 기존 제품 정보 갱신
                category_id = self._get_or_create_category_id(con, product_info["category"])

                con.execute(
                    """
                    UPDATE products
                       SET name = ?, description = ?, price = ?, image_url = ?, updated_at = ?
                     WHERE id = ?
                    """,
                    (
                        product_info["name"],
                        product_info["description"],
                        product_info["price"],
                        product_info["image_url"],
                        now,
                        existing_id,
                    ),
                )

                # 카테고리 업데이트: 기존 삭제 후 재등록
                con.execute(
                    "DELETE FROM product_categories WHERE product_id = ?",
                    (existing_id,),
                )
                con.execute(
                    "INSERT INTO product_categories (product_id, category_id) VALUES (?, ?)",
                    (existing_id, category_id),
                )

                # 속성 업데이트: 기존 삭제 후 재등록
                con.execute(
                    "DELETE FROM product_attributes WHERE product_id = ?",
                    (existing_id,),
                )
                attributes = product_info.get("attributes", {})
                print(f"   💾 속성 {len(attributes)}개 저장 준비")
                for order, (attr_name, attr_value) in enumerate(attributes.items()):
                    con.execute(
                        """INSERT INTO product_attributes
                           (product_id, attribute_name, attribute_value, sort_order, created_at, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (existing_id, attr_name, str(attr_value), order, now, now),
                    )
                print(f"   ✅ 속성 {len(attributes)}개 저장 완료")

                con.commit()
                con.close()
                print(f"  ✏️  [{existing_id}] {product_info['name']} 업데이트 완료")
                return existing_id
            else:
                # 신규 등록 모드
                category_id = self._get_or_create_category_id(con, product_info["category"])

                cur = con.execute(
                    """
                    INSERT INTO products
                        (name, description, price, image_url, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        product_info["name"],
                        product_info["description"],
                        product_info["price"],
                        product_info["image_url"],
                        now,
                        now,
                    ),
                )
                product_id = cur.lastrowid

                con.execute(
                    "INSERT INTO product_categories (product_id, category_id) VALUES (?, ?)",
                    (product_id, category_id),
                )

                attributes = product_info.get("attributes", {})
                print(f"   💾 속성 {len(attributes)}개 저장 준비")
                for order, (attr_name, attr_value) in enumerate(attributes.items()):
                    con.execute(
                        """INSERT INTO product_attributes
                           (product_id, attribute_name, attribute_value, sort_order, created_at, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (product_id, attr_name, str(attr_value), order, now, now),
                    )
                print(f"   ✅ 속성 {len(attributes)}개 저장 완료")

                con.commit()
                con.close()
                if update_mode:
                    print(f"  ✨ [{product_id}] {product_info['name']} 신규 등록")
                return product_id
        except Exception as e:
            print(f"❌ 상품 등록 실패: {e}")
            try:
                con.rollback()
                con.close()
            except Exception:
                pass
            return None

    # ── Main flow ────────────────────────────────────────────────

    def _run_once(self, query: str, update_mode: bool = False, search_image: bool = True) -> bool:
        """검색 → Ollama 정제 → DB 등록 (또는 업데이트)"""
        print(f"\n🔍 '{query}' 검색 중...")
        results = self.search_product(query)
        if not results:
            print("검색 결과가 없습니다.")
            return False

        print(f"   {len(results)}개 결과 수집 완료.")
        print(f"🤖 Ollama({self.ollama_model})로 상품 정보 정제 중...")

        product = self.refine_with_ollama(query, results, search_image=search_image)

        # 기존 제품 ID 미리 조회 (update_mode일 때 표시용)
        existing_id: "int | None" = None
        if update_mode:
            try:
                con = sqlite3.connect(self.db_path)
                existing_id = _get_product_by_name(con, product["name"])
                con.close()
            except Exception:
                pass

        # 수집 결과 요약 출력
        price_str = f"₩{product['price']:,}" if product["price"] else "가격 미정"
        mode_label = "업데이트 모드" if update_mode else "신규 등록 모드"
        print(f"\n📊 수집 결과 ({mode_label}):")
        if update_mode and existing_id is not None:
            print(f"   상품명:   {product['name']} (기존 ID: {existing_id})")
        else:
            print(f"   상품명:   {product['name']}")
        print(f"   가격:     {price_str}")
        print(f"   카테고리: {product['category']}")
        print(f"   설명:     {product['description'][:80]}")
        # 이미지 URL 표시
        if product.get('image_url'):
            img_preview = product['image_url'][:60] + ("..." if len(product['image_url']) > 60 else "")
            print(f"   이미지:   {img_preview}")
        # 속성 정보 표시
        if product.get('attributes'):
            print(f"   속성:     ")
            for attr_name, attr_value in list(product['attributes'].items())[:5]:
                print(f"     - {attr_name}: {attr_value}")
            if len(product['attributes']) > 5:
                print(f"     ... 외 {len(product['attributes']) - 5}개")
        print()

        pid = self.insert_product(product, update_mode=update_mode)
        if pid is not None:
            if not update_mode:
                print(f"  ✅ [{pid}] {product['name']}  {price_str}")
            return True
        else:
            print(f"  ❌ {product['name']} 등록 실패")
            return False

    def run_interactive(self) -> None:
        print("tiny-mall 상품 수집 CLI (Ollama 정제) (종료: Ctrl+C)")
        while True:
            try:
                query = input("\n🤖 상품명 입력: ").strip()
                if not query:
                    continue
                self._run_once(query)
                again = input("\n다른 상품 등록하시겠습니까? (y/n): ").strip().lower()
                if again != "y":
                    break
            except (KeyboardInterrupt, EOFError):
                print("\n종료합니다.")
                break


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

def _parse_args():
    import argparse
    parser = argparse.ArgumentParser(description="tiny-mall 상품 수집 CLI (Ollama 정제)")
    parser.add_argument("query", nargs="*", help="검색할 상품명")
    parser.add_argument("--model", default=OLLAMA_MODEL, help=f"Ollama 모델명 (기본: {OLLAMA_MODEL})")
    parser.add_argument("-1", "--once", action="store_true", help="1개 상품만 처리하고 종료")
    parser.add_argument("-u", "--update", action="store_true", help="기존 제품 업데이트 모드")
    parser.add_argument("--no-images", action="store_true", help="이미지 검색 스킵 (빠른 등록, deprecated: 기본값이 이미 스킵)")
    parser.add_argument("--with-images", action="store_true", help="이미지 검색 포함하여 등록 (느림)")
    parser.add_argument("--image-only", action="store_true", help="기존 상품의 이미지만 검색해서 업데이트")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    etl = TinyMallETL(ollama_model=args.model)

    if args.image_only:
        # 이미지 검색 모드
        if args.query:
            product_name = " ".join(args.query)
            etl.update_product_image(product_name)
        else:
            print("❌ 상품명을 입력하세요.")
    else:
        # 기본 상품 등록 모드
        update_mode = args.update
        search_image = args.with_images  # 기본값: False (이미지 스킵), --with-images 시 True

        if args.query:
            query = " ".join(args.query)
            etl._run_once(query, update_mode=update_mode, search_image=search_image)
            # -1/--once 옵션이 없으면 추가 상품 등록 여부 확인
            if not args.once:
                again = input("\n다른 상품 등록하시겠습니까? (y/n): ").strip().lower()
                if again == "y":
                    etl.run_interactive()
        else:
            etl.run_interactive()
