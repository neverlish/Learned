---
title: 카테고리 테이블 계약
created: 2026-12-13
updated: 2026-12-13
type: entity
tags: [dba, database]
sources: [PRD/DBA/PRD-DBA-003_카테고리테이블설계.md]
confidence: high
---

# 카테고리 테이블 계약

## 위치 및 관계
- Prisma 모델: `backend/prisma/schema.prisma`의 `Category`
- 물리 테이블: SQLite `categories`
- 증분 마이그레이션: `backend/prisma/migrations/20261213001000_create_categories_table/migration.sql`
- 각 카테고리는 필수 `user_id` 외래키로 `users.id`를 참조한다. 사용자 삭제 시 해당 카테고리는 연쇄 삭제된다.

## 컬럼 및 제약
`id`는 Prisma Client가 UUID를 생성하는 TEXT 기본키다. `name`과 `user_id`는 필수이며, `color`, `deleted_at`은 NULL 허용이다. `color`는 NULL이 아니면 SQLite 마이그레이션의 CHECK 제약으로 `#` 뒤에 16진수 6자리(`#RRGGBB`, 대소문자 허용)만 허용한다. `created_at`, `updated_at`의 기본값은 SQLite `CURRENT_TIMESTAMP`이고 `updated_at` 갱신은 Prisma `@updatedAt`이 관리한다.

`idx_categories_user_name`은 사용자별 이름 조회를 위한 일반 인덱스다. 부분 유니크 인덱스 `idx_categories_user_name_active`는 활성(`deleted_at IS NULL`) 카테고리끼리만 사용자별 이름 중복을 막으며, soft delete 후 이름 재사용을 허용한다.

## 검증 및 사용
마이그레이션은 기존 사용자 테이블 이후 `prisma migrate deploy`로 적용한다. `cd backend && npm run test:db`의 카테고리 테스트는 기본값, NOT NULL, 외래키, 사용자별 유니크 제약, 삭제 연쇄 동작, 인덱스를 검사한다.
