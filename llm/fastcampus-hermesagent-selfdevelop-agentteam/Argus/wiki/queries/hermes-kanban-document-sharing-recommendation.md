---
title: Hermes Kanban 문서 공유 추천안
created: 2026-06-30
updated: 2026-06-30
type: query
tags: [collaboration, kanban, wiki, documentation, frontend, backend, dba, api-contract, database, adr, review]
sources:
  - raw/articles/hermes-kanban-overview-2026-06-30.md
  - raw/articles/hermes-kanban-worker-lanes-2026-06-30.md
  - raw/articles/karpathy-llm-wiki-2026-06-30.md
confidence: high
---

# Hermes Kanban 문서 공유 추천안

## 한 줄 요약

세 가지 영역을 명확히 분리해서 운영합니다:
- **Kanban** = 누가 무엇을 지금 하는지
- **LLM Wiki** = 왜/어떻게 합의했는지
- **Repo docs** = 코드와 함께 배포될 최종 계약

## 폴더 구조

```
wiki/
  concepts/multi-agent-document-sharing.md
  queries/hermes-kanban-document-sharing-recommendation.md
repo/
  DOCUMENTS.md
  docs/contracts/api.md
  docs/contracts/db-schema.md
  docs/decisions/adr-0001-*.md
  docs/runbooks/*.md
```

## 각 에이전트의 역할

| 에이전트 | 역할 |
|----------|------|
| **프론트엔드** | 화면 요구사항, API 요청/응답 예시, 에러 상태를 `contracts/api.md`에 연결 |
| **백엔드** | 엔드포인트, validation, auth, DB 영향도를 계약 문서에 갱신 |
| **DBA** | 테이블/인덱스/마이그레이션/롤백을 `contracts/db-schema.md`에 갱신 |
| **리뷰어** | 코드 변경과 문서 계약이 일치하는지 확인 |
| **오케스트레이터** | Kanban dependency 링크와 문서 링크만 관리 |

## 티켓 템플릿

```markdown
Goal: (한 문장으로 목표)
Role: frontend | backend | dba | reviewer
Scope: (포함 범위)
Out of scope: (제외 범위)
Docs:
- wiki: [[...]]
- repo: docs/...
Acceptance:
- [ ] 코드/테스트 완료
- [ ] docs_updated 메타데이터 작성
- [ ] 리뷰어 계약 일치 확인
Depends on: (의존 테스크)
```

## 완료 메타데이터 템플릿

```json
{
  "changed_files": [],
  "verification": [],
  "docs_updated": [],
  "dependencies": [],
  "residual_risk": []
}
```

## 하면 안 되는 것

- 설계 결정을 Kanban 코멘트에만 남기기
- API/DB 변경을 코드에만 반영하고 문서는 건너뛰기
- 보존해야 할 산출물을 scratch workspace에 저장하기
- 모든 것을 한 문서에 계속 쌓아두기

## 기본 규칙

1. 프로젝트별 Kanban board 1개
2. profile/assignee: `orchestrator`, `frontend`, `backend`, `dba`, `reviewer`
3. 모든 티켓은 Wiki 또는 repo docs 링크 1개 이상 포함
4. `docs_updated` 없는 구현 티켓은 리뷰 통과 불가
