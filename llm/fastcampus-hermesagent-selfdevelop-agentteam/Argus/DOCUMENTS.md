# Argus 문서 공유 규칙

이 파일이 프로젝트 문서 공유 규칙의 기준입니다.

## 최우선 규칙: 모든 문서는 반드시 한글로 작성

- 이 프로젝트의 모든 문서, Wiki, Kanban 티켓 설명, 완료/차단 코멘트, 리뷰 코멘트는 반드시 한글로 작성한다.
- 영어로 작성하지 않는다. 영어 원문 자료를 참고했더라도 최종 정리는 한글로 번역/요약한다.
- 기술 용어는 필요한 경우 English technical term을 병기할 수 있지만, 설명 문장은 한글이어야 한다.
- 코드 식별자, 파일명, API path, DB column, 명령어, 로그 원문은 예외적으로 원문을 유지할 수 있다.
- 에이전트가 영어로 산출물을 작성하면 미완료로 간주하고 한글로 다시 작성해야 한다.

## 원칙

| 위치 | 역할 | 보관할 내용 |
|---|---|---|
| `DOCUMENTS.md` | 문서 운영 규칙 | 에이전트들이 따라야 할 문서 작성/공유 원칙 |
| `wiki/` | LLM Wiki | 리서치, 개념 정리, 의사결정 배경, 반복 참조 지식 |
| `docs/` | Repo docs | 코드와 함께 버전 관리될 API/DB/운영 계약 |
| Hermes Kanban | 작업 큐 | 담당자, 상태, 완료 조건, 짧은 핸드오프 |

## 기본 규칙

1. 장기 규칙은 Kanban 티켓이 아니라 문서에 남긴다.
2. 티켓에는 작업 목표, 범위, 완료 조건, 관련 문서 링크만 둔다.
3. API/DB/배포/권한처럼 역할 간 충돌이 생길 수 있는 내용은 반드시 문서화한다.
4. 구현 티켓 완료 시 `docs_updated` metadata를 남긴다.
5. 문서와 코드가 다르면 리뷰어는 티켓을 완료 처리하지 않는다.

## 역할별 책임

- 오케스트레이터: 티켓 분해, 의존성 연결, 문서 링크 확인. 직접 구현하지 않는다.
- 프론트엔드: 화면 요구사항, API 요청/응답 예시, 에러 상태를 문서에 반영한다.
- 백엔드: 엔드포인트, validation, auth, DB 영향 범위를 문서에 반영한다.
- DBA: 테이블, 인덱스, 마이그레이션, 롤백 조건을 문서에 반영한다.
- 리뷰어: 코드 변경과 문서 계약이 일치하는지 확인한다.

## 권장 문서 위치

```text
wiki/
  concepts/        # 개념/운영 원칙/배경 지식
  queries/         # 특정 질문에 대한 리서치 결과
  raw/             # 원본 자료, 수정 금지

docs/
  contracts/
    api.md         # 프론트 ↔ 백엔드 API 계약
    db-schema.md   # 백엔드 ↔ DBA DB 계약
  decisions/
    adr-0001-*.md  # 주요 기술 결정
  runbooks/        # 배포, 롤백, 장애 대응
```

## Kanban 티켓 템플릿

```md
Goal:
Role: frontend | backend | dba | reviewer | orchestrator
Scope:
Out of scope:
Docs:
- wiki: ...
- repo: docs/...
Acceptance:
- [ ] code/test done
- [ ] docs_updated metadata filled
- [ ] reviewer checked contract drift
Depends on:
```

## 완료 metadata 템플릿

```json
{
  "changed_files": [],
  "verification": [],
  "docs_updated": [],
  "dependencies": [],
  "residual_risk": []
}
```

## 하지 말 것

- 설계 결정을 Kanban 코멘트에만 남기지 않는다.
- API/DB 변경을 코드에만 반영하지 않는다.
- 보존해야 할 산출물을 scratch workspace에만 두지 않는다.
- `wiki/queries/`를 운영 규칙의 기준 문서처럼 쓰지 않는다.
