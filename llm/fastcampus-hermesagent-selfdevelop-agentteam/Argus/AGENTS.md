# Argus — 에이전트 협업 가이드 (Hermes Kanban)

> Hermes Kanban 기반으로 `backend` · `frontend` · `dba` 3개 profile이 협업하는 방식.
> 공식 문서: https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban

---

## 1. 역할별 Profile

| Profile | 담당 | 작업 폴더 |
|---------|------|----------|
| `dba` | DB 스키마, 마이그레이션, 인덱스 (SQLite/Prisma) | `backend/prisma/` |
| `backend` | API, 인증, 비즈니스 로직 (Express + Prisma) | `backend/` |
| `frontend` | UI/UX, API 연동 (React + Tailwind) | `frontend/` |

> 의존 방향: **dba → backend → frontend**
> `backend`가 DB 작업이 필요하면 `dba`에게 티켓을 만들고 `--parents`로 연결한다.

---

## 2. 티켓 작성 규칙 (공통)

1. **티켓 제목·본문·코멘트는 반드시 한글로 작성한다.**
2. 모든 티켓은 관련 PRD 문서(`PRD/`) 링크를 본문에 포함한다.
3. 담당자(`--assignee`)는 `backend` · `frontend` · `dba` 중 하나만 지정한다.
4. 의존 관계가 있으면 `--parents <id>`로 연결한다. 부모가 `done`이면 자식이 자동으로 `ready`로 승격된다.
5. 작업 전·후 반드시 `wiki/`를 갱신한다 (아래 §5 참고).

### 한글 티켓 템플릿 (본문)
```markdown
목표: (한 문장)
담당: backend | frontend | dba
범위: (포함)
제외: (빼야 할 것)
문서:
- PRD: PRD/BACKEND/PRD-BE-003_TODO생성API.md
- wiki: [[관련-페이지]]
완료 기준:
- [ ] 코드/테스트 완료
- [ ] wiki 갱신
의존: (상위 티켓 id)
```

---

## 3. CLI 명령어 (인간/오케스트레이터)

```bash
# 보드 초기화 (최초 1회)
hermes kanban init
hermes gateway start

# 티켓 생성 — 한글 제목
hermes kanban create "회원 테이블 스키마 설계" --assignee dba

# 의존성 포함 생성 (backend가 dba 작업이 필요할 때)
hermes kanban create "회원가입 API 구현" --assignee backend --parents <dba_티켓_id>

# 현황 확인
hermes kanban list
hermes kanban show <id>
hermes kanban watch

# 완료 / 차단 / 코멘트
hermes kanban complete <id> --result "요약"
hermes kanban block <id> "사유"
hermes kanban comment <id> "내용"
```

---

## 4. 핸드오프 규칙

작업을 마친 profile은 **후속 profile에게 티켓을 남겨 요청**한다.

### 4.1 backend → dba (DB 작업 요청)
```bash
# 1. dba 티켓 생성
hermes kanban create "users 테이블 생성" --assignee dba \
  --body "PRD/DBA/PRD-DBA-001 참고. Soft Delete, UNIQUE(email) 포함."

# 2. backend 티켓을 dba 티켓의 자식으로 연결
hermes kanban create "회원가입 API 구현" --assignee backend \
  --parents <dba_티켓_id>
```
→ dba 작업 `done` 시 backend 티켓이 자동 `ready`.

### 4.2 backend → frontend (API 스펙 전달)
backend 완료 시 `kanban_complete` 메타데이터에 엔드포인트/응답 예시를 남기고,
frontend 티켓에 코멘트로 스펙을 전달한다.
```bash
hermes kanban comment <frontend_티켓_id> "POST /api/auth/register 응답 스펙 확정 (PRD-BE-001)"
```

### 4.3 작업자(워커)는 툴을 쓴다
dispatcher가 spawn한 워커는 CLI가 아닌 `kanban_*` 툴로 보드를 조작한다:
`kanban_show` → 작업 → `kanban_heartbeat` → `kanban_complete(summary, metadata)` 또는 `kanban_block(reason)`.

---

## 5. wiki 업데이트 (작업 전/후 필수)

`wiki/`는 장기 지식베이스다. 티켓 1개짜리 임시 정보는 Kanban 코멘트에, 반복 참조되는 규칙·계약·의사결정은 wiki 페이지로 승격한다.

- **작업 전**: 관련 wiki 페이지(`wiki/index.md`에서 검색)를 읽고 맥락 파악.
- **작업 후**: 계약/스키마/권한 등 변경이 있으면 페이지 갱신 후 `index.md`·`log.md`에 기록.

### wiki 작성 규칙 (SCHEMA.md 요약)
- 파일명: `lowercase-kebab-case.md`, YAML frontmatter 필수.
- 폴더: `concepts/` `entities/` `comparisons/` `queries/` `raw/`(원본, 수정 금지).
- 신규/수정 페이지는 `index.md`에 링크 추가, `log.md`에 한 줄 기록.
- 태그 예산: `collaboration, kanban, wiki, frontend, backend, dba, api-contract, database, adr, handoff`.

### 작업 전·후 체크
```
[전] 관련 wiki/PRD 문서 읽기 → 맥락 이해
[후] 변경 사항 wiki 반영 → index.md / log.md 갱신 → 티켓 complete 메타데이터에 docs_updated 기록
```

---

## 6. 완료 메타데이터 (kanban_complete)

```json
{
  "changed_files": ["backend/src/..."],
  "verification": ["npm run test"],
  "docs_updated": ["wiki/entities/users-table.md", "PRD/DBA/PRD-DBA-001_회원테이블설계.md"],
  "dependencies": ["<상위 티켓 id>"],
  "residual_risk": []
}
```
> `docs_updated`가 비어 있으면 구현 티켓 리뷰 통과 불가.

---

## 7. 하면 안 되는 것

- 설계 결정을 Kanban 코멘트에만 남기기 (→ wiki로 승격)
- API/DB 변경을 코드에만 반영하고 wiki/PRD 건너뛰기
- 보존해야 할 산출물을 scratch workspace에 두기 (완료 시 삭제됨)
- 한글이 아닌 티켓 작성
