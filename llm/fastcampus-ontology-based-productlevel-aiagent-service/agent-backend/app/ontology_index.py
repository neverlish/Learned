"""Ontology 인덱스 --- 임베딩 기반 1차 검색.

설계 의도
---------
- 모든 클래스 / 카테고리 / 도출 분류의 라벨 + 설명을 임베딩하여
  in-memory 리스트로 보관합니다.
- top-k 검색은 numpy 벡터 dot product (단위 벡터 가정 + 정규화) 로
  상수 시간에 가까운 cosine 유사도를 계산합니다.
- 카테고리가 수만 항목이 되어도 코드 경로는 동일합니다.
"""

from __future__ import annotations

from typing import Iterable, Optional

import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from rdflib import Graph, Literal
from rdflib.namespace import RDF, RDFS

from . import ollama_client


MALL_IRI = "https://fastcampus.co.kr/data_online_ontology2/"


# 도출 분류 (SWRL 결과로 abox_inferred 에 박혀 있음)
_DERIVED_CLASSES = {
    "HighRated": "리뷰 평점이 높은 상품",
    "BudgetFriendly": "가격이 저렴한 상품",
    "StudentFriendly": "학생에게 적합한 상품",
    "Electronics": "전자제품 분류",
    "BestDeal": "가성비가 우수한 상품",
}

# 페르소나 (UI 드롭다운용)
_PERSONAS = {
    "student": {"label": "학생", "description": "가성비 + 적정 가격"},
    "professional": {"label": "전문가", "description": "고성능 우선"},
    "value_shopper": {"label": "가성비 쇼퍼", "description": "저예산 우선"},
    "general": {"label": "일반", "description": "범용 추천"},
}


class OntologyEntity(BaseModel):
    """임베딩 인덱스의 단위 항목."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    iri: str
    label: str
    kind: str = Field(description="class | category | derived | persona")
    description: Optional[str] = None
    embedding: list[float] = Field(default_factory=list)


# 라벨 직후에 등장하면 \"수식어 위치\" 로 간주해 substring 매칭을 무효화하는
# 한국어 토큰 모음. 정확한 형태소 분석 대신 흔한 패턴만 잡습니다.
_MODIFIER_NEXT_CHARS: tuple[str, ...] = ("용", "의")
_MODIFIER_PHRASE_PREFIXES: tuple[str, ...] = (
    "에 맞는",
    "을 위한",
    "를 위한",
    "에 어울리는",
    "에 적합한",
)


def _is_modifier_position(tail: str) -> bool:
    """라벨 직후 ``tail`` 이 한국어 수식어 패턴이면 True.

    예: \"노트북\" 매칭 후 tail 이 \"용 햄버거\" 이면 \"노트북\" 은 수식어
    역할이므로 주제 매칭으로 간주하지 않습니다.
    """
    if not tail:
        return False
    if tail[0] in _MODIFIER_NEXT_CHARS:
        return True
    stripped = tail.lstrip()
    return any(stripped.startswith(p) for p in _MODIFIER_PHRASE_PREFIXES)


def _classify_kind(iri: str, fallback: str = "class") -> str:
    """IRI 의 마지막 segment + 알려진 도출 분류 목록으로 종류를 분류합니다."""
    last = iri.rsplit("/", 1)[-1].rsplit("#", 1)[-1]
    if last in _DERIVED_CLASSES:
        return "derived"
    if "category" in iri.lower() or "Category" in last:
        return "category"
    return fallback


def extract_all_entities(graph: Graph) -> list[tuple[str, str, Optional[str]]]:
    """클래스 + 카테고리 + 도출 분류 메타데이터를 한 번에 추출합니다.

    Returns
    -------
    list[(iri, label, description)]
    """
    out: list[tuple[str, str, Optional[str]]] = []
    seen: set[str] = set()

    # 1. mall:Category 인스턴스 (카테고리 이름)
    cat_q = f"""
    PREFIX mall: <{MALL_IRI}>
    SELECT ?c ?name WHERE {{
      ?c a mall:Category .
      ?c mall:hasCategoryName ?name .
    }}
    """
    for row in graph.query(cat_q):
        iri = str(row["c"])
        name = str(row["name"])
        if iri in seen:
            continue
        seen.add(iri)
        out.append((iri, name, f"카테고리 {name}"))

    # 2. mall: 네임스페이스의 도출 분류 (HighRated 등)
    for cls_name, desc in _DERIVED_CLASSES.items():
        iri = f"{MALL_IRI}{cls_name}"
        if iri in seen:
            continue
        seen.add(iri)
        out.append((iri, cls_name, desc))

    # 3. ?cls a owl:Class --- 일반 클래스 (Product / Review 등)
    cls_q = """
    SELECT DISTINCT ?cls ?label WHERE {
      ?cls a <http://www.w3.org/2002/07/owl#Class> .
      OPTIONAL { ?cls <http://www.w3.org/2000/01/rdf-schema#label> ?label }
    }
    """
    for row in graph.query(cls_q):
        iri = str(row["cls"])
        if not iri.startswith(MALL_IRI):
            continue
        if iri in seen:
            continue
        seen.add(iri)
        last = iri.rsplit("/", 1)[-1]
        label = str(row["label"]) if row["label"] is not None else last
        out.append((iri, label, f"클래스 {last}"))

    # 4. 페르소나 (라벨 매칭용)
    for key, meta in _PERSONAS.items():
        iri = f"{MALL_IRI}persona/{key}"
        seen.add(iri)
        out.append((iri, meta["label"], meta["description"]))

    return out


class OntologyIndex:
    """in-memory 임베딩 인덱스 + top-k cosine 검색."""

    def __init__(self, entities: list[OntologyEntity]) -> None:
        self.entities = entities
        if entities:
            self._matrix = np.vstack([np.array(e.embedding, dtype=np.float32) for e in entities])
            # 정규화 (cosine = dot product 가 되도록)
            norms = np.linalg.norm(self._matrix, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            self._matrix = self._matrix / norms
        else:
            self._matrix = np.zeros((0, 0), dtype=np.float32)

    def __len__(self) -> int:
        return len(self.entities)

    def search(self, query_embedding: Iterable[float], k: int = 5) -> list[dict]:
        """cosine 유사도 기반 top-k 후보를 반환합니다."""
        if not self.entities:
            return []
        q = np.array(list(query_embedding), dtype=np.float32)
        n = float(np.linalg.norm(q)) or 1.0
        q = q / n
        scores = self._matrix @ q
        order = np.argsort(-scores)[:k]
        out: list[dict] = []
        for i in order:
            e = self.entities[int(i)]
            out.append(
                {
                    "iri": e.iri,
                    "label": e.label,
                    "kind": e.kind,
                    "description": e.description,
                    "score": float(scores[int(i)]),
                }
            )
        return out

    def find_subject_in_text(self, text: str) -> Optional[dict]:
        """텍스트에 카테고리 / 도출 분류 라벨이 \"주제\" 위치로 등장하면
        해당 항목을 반환합니다 (없으면 ``None``).

        임베딩 / LLM 과 독립된 결정적 매칭입니다. 단, 단순 substring 매칭
        만으로는 \"노트북용 햄버거\" 처럼 라벨이 수식어로 쓰인 경우를
        구분하지 못하므로, 매칭 직후에 한국어 수식어 토큰 (\"용\", \"의\",
        \"에 맞는\" 등) 이 이어지면 그 매칭을 건너뛰고 다음 occurrence 를
        검사합니다. 모두 수식어 위치라면 ``None`` 으로 빠져 LLM 의미
        검증으로 위임합니다.
        """
        if not text:
            return None
        text_lower = text.lower()
        for e in self.entities:
            if e.kind not in {"category", "derived"}:
                continue
            if not e.label:
                continue
            label = e.label.lower()
            if not label:
                continue
            start = 0
            while True:
                idx = text_lower.find(label, start)
                if idx < 0:
                    break
                tail_start = idx + len(label)
                tail = text_lower[tail_start:]
                if _is_modifier_position(tail):
                    # 라벨이 수식어로 쓰임 (예: "노트북용") --- 다음 occurrence 시도
                    start = tail_start
                    continue
                return {
                    "iri": e.iri,
                    "label": e.label,
                    "kind": e.kind,
                    "description": e.description,
                }
        return None

    # 메타데이터 노출 (UI 동적 채움용)
    def structure(self) -> dict:
        """카테고리 / 페르소나 / 분류 메타데이터를 직렬화합니다."""
        categories = [e.label for e in self.entities if e.kind == "category"]
        classifications = {
            cls: desc for cls, desc in _DERIVED_CLASSES.items()
        }
        return {
            "categories": sorted(set(categories)),
            "personas": _PERSONAS,
            "classifications": classifications,
        }


def build_index(graph: Graph) -> OntologyIndex:
    """ontology 그래프에서 인덱스를 한 번에 빌드합니다.

    Notes
    -----
    - lifespan 에서 한 번만 호출.
    - mock 환경 (OLLAMA_MOCK=1) 에서도 동일 경로로 동작합니다.
    """
    raw = extract_all_entities(graph)
    entities: list[OntologyEntity] = []
    for iri, label, desc in raw:
        text = f"{label}. {desc or ''}"
        emb = ollama_client.embed(text)
        kind = "persona" if "/persona/" in iri else _classify_kind(iri)
        entities.append(
            OntologyEntity(
                iri=iri,
                label=label,
                kind=kind,
                description=desc,
                embedding=emb,
            )
        )
    return OntologyIndex(entities)


def get_price_range(graph: Graph) -> dict[str, float]:
    """ontology 그래프에서 가격 min/max 를 추출합니다 (UI 슬라이더용)."""
    sparql = f"""
    PREFIX mall: <{MALL_IRI}>
    SELECT (MIN(?price) AS ?lo) (MAX(?price) AS ?hi) WHERE {{
      ?p mall:hasPrice ?price .
    }}
    """
    lo, hi = 0.0, 5_000_000.0
    for row in graph.query(sparql):
        if row["lo"] is not None:
            lo = float(str(row["lo"]))
        if row["hi"] is not None:
            hi = float(str(row["hi"]))
    return {"min": lo, "max": hi}
