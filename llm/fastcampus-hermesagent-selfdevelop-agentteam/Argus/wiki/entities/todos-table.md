---
title: TODO 테이블 계약
created: 2026-12-13
updated: 2026-12-13
type: entity
tags: [dba, database]
sources: [PRD/DBA/PRD-DBA-002_TODO테이블설계.md]
confidence: high
---

# TODO 테이블 계약

## 위치 및 관계
- Prisma 모델: `backend/prisma/schema.prisma`의 `Todo`
- 물리 테이블: SQLite `todos`
- 증분 마이그레이션: `backend/prisma/migrations/20261213002000_create_todos_table/migration.sql`
- 필수 `user_id`는 `users.id`를 참조하며 사용자 삭제 시 TODO를 연쇄 삭제한다. nullable `category_id`는 `categories.id`를 참조하며 카테고리 삭제 시 NULL이 된다.

## 컬럼·제약·인덱스
- `id`: UUID 기본값을 갖는 TEXT 기본키. `user_id`, `title`은 필수.
- `description`, `due_date`, `category_id`, `completed_at`, `deleted_at`은 NULL 허용. `due_date`는 PRD 상세 설계대로 `YYYY-MM-DD` 문자열로 저장한다.
- `is_completed`는 기본값 false, `priority`는 기본값 `MEDIUM`이며 SQLite CHECK가 `LOW`, `MEDIUM`, `HIGH`만 허용한다.
- `created_at`, `updated_at`은 `CURRENT_TIMESTAMP` 기본값을 가지며 Prisma `@updatedAt`이 수정 시각 갱신을 관리한다.
- `deleted_at`은 소프트 삭제 표시이며 행은 유지된다.
- `idx_todos_user_completed`, `idx_todos_due_date`, `idx_todos_category`, `idx_todos_priority`, `idx_todos_user_due` 인덱스를 둔다.

## 검증
`cd backend && npm run test:db`는 기본값, 필수값, 사용자 FK, 우선순위 CHECK, 카테고리 `SET NULL`, 사용자 삭제 CASCADE, 소프트 삭제 행 보존, 인덱스를 확인한다. 신규 개발 DB에는 `npx prisma migrate deploy`로 users, categories 이후 순서대로 적용한다.
