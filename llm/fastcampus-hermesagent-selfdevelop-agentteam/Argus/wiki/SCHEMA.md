# Wiki Schema

## Domain
Argus 프로젝트의 멀티 에이전트 협업 지식베이스. Hermes Kanban으로 프론트엔드, 백엔드, DBA, 리뷰어, 오케스트레이터 에이전트가 티켓을 나눠 작업할 때 필요한 공유 문서, 계약, 의사결정, 핸드오프 규칙을 다룬다.

## Conventions
- 파일명: lowercase-kebab-case.md
- 모든 위키 페이지는 YAML frontmatter를 가진다.
- 에이전트 작업 지시는 Kanban 티켓에, 장기 지식은 Wiki 문서에 둔다.
- 새/수정 페이지는 index.md에 추가하고 log.md에 기록한다.
- 코드/DB/API 변경은 관련 계약 문서 링크를 Kanban 완료/차단 코멘트에 남긴다.
- `raw/`는 원본 보관소이며 수정하지 않는다.

## Frontmatter
```yaml
---
title: Page Title
created: YYYY-MM-DD
updated: YYYY-MM-DD
type: entity | concept | comparison | query | summary
tags: [from taxonomy below]
sources: [raw/articles/source-name.md]
confidence: high | medium | low
---
```

## Tag Taxonomy
- collaboration
- kanban
- wiki
- documentation
- frontend
- backend
- dba
- api-contract
- database
- adr
- handoff
- review
- workflow
- hermes

## Page Thresholds
- 반복 참조될 협업 규칙, 계약, 의사결정은 페이지로 만든다.
- 티켓 1개에만 필요한 임시 정보는 Kanban 코멘트에 둔다.
- API/DB/권한/배포처럼 역할 간 충돌 가능성이 있으면 Wiki에 승격한다.
