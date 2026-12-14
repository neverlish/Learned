# Wiki Log

> Chronological record of all wiki actions. Append-only.
> Format: `## [YYYY-MM-DD] action | subject`

## [2026-12-13] update | 카테고리 이름 soft delete 재사용
- SQLite 부분 유니크 인덱스를 활성 카테고리에만 적용하고, API 회귀 테스트와 카테고리 API/테이블 계약을 동기화.

## [2026-12-13] update | 카테고리 API 계약
- JWT access 인증 기반 카테고리 CRUD, 사용자별 격리, TODO 건수·삭제 연동 계약을 추가하고 API 회귀 테스트를 보강.

## [2026-12-13] update | 로그인 실패 로그 및 자동 검증
- 실패 로그인 WARN 필드와 민감정보 제외 원칙을 계약에 명시하고, 실제 SQLite 기반 로그인 API 테스트 범위를 반영.

## [2026-12-13] create | 로그인 API 계약
- `entities/login-api.md`에 로그인 요청·응답, JWT/쿠키, 계정 상태 오류 및 시도 제한 계약을 기록하고 index.md에 등록.

## [2026-12-13] create | 회원가입 API 계약
- `entities/register-api.md`에 요청·응답, 입력 검증, 오류 코드, bcrypt 및 분당 5회 제한 계약을 기록하고 index.md에 등록.

## [2026-12-13] create | TODO 테이블 계약
- `entities/todos-table.md`에 TODO의 Prisma/SQLite 컬럼, 외래키, 우선순위 제약, 인덱스 및 검증 방법을 기록하고 index.md에 등록.

## [2026-12-13] update | 카테고리 색상 형식 제약
- SQLite CHECK 제약으로 NULL 또는 `#RRGGBB`만 허용하도록 보강하고, Prisma 주석·계약 문서·회귀 테스트를 동기화.

## [2026-12-13] create | 카테고리 테이블 계약
- `entities/categories-table.md`에 Category 모델, 사용자 외래키, 사용자별 이름 유니크 제약, 인덱스 및 SQLite 마이그레이션 계약을 기록하고 index.md에 등록.

## [2026-12-13] create | 회원 테이블 계약
- `entities/users-table.md`에 User 모델, SQLite 제약조건·인덱스·마이그레이션 사용법을 기록하고 index.md에 등록.

## [2026-12-13] frontend | 로그인 화면 및 API 연동 구현
- `POST /api/auth/login` 쿠키 포함 연동, Access Token 저장/Remember Me, 에러·로딩·비밀번호 표시 상태를 로그인 API 계약에 기록.
- 로그인 API 계약 문서에서 프론트엔드 연동 방식을 확인할 수 있도록 index 설명을 보강.

## [2026-12-13] frontend | 회원가입 화면 및 API 연동 계약
- `entities/register-frontend.md`에 회원가입 화면의 입력 검증, API 오류 매핑, 성공 후 로그인 흐름 및 약관 본문 범위를 기록하고 index.md에 등록.

## [2026-06-30] create | Argus multi-agent wiki initialized
- Created SCHEMA.md, index.md, log.md
- Domain: Hermes Kanban 기반 멀티 에이전트 협업 문서 공유

## [2026-06-30] query | Hermes Kanban 문서 공유 방식 정리
- Created raw/articles/hermes-kanban-overview-2026-06-30.md
- Created raw/articles/hermes-kanban-worker-lanes-2026-06-30.md
- Created raw/articles/karpathy-llm-wiki-2026-06-30.md
- Created concepts/multi-agent-document-sharing.md
- Created queries/hermes-kanban-document-sharing-recommendation.md
