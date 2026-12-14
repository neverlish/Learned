---
title: 회원 테이블 계약
created: 2026-12-13
updated: 2026-12-13
type: entity
tags: [dba, database]
sources: [PRD/DBA/PRD-DBA-001_회원테이블설계.md]
confidence: high
---

# 회원 테이블 계약

## 위치
- Prisma 모델: `backend/prisma/schema.prisma`의 `User`
- 물리 테이블: SQLite `users`
- 초기 마이그레이션: `backend/prisma/migrations/20261213000000_create_users_table/migration.sql`

## 컬럼과 무결성
`id`는 Prisma Client에서 UUID를 생성하는 필수 TEXT 기본키다. `email`, `password_hash`는 필수이며, `email`과 nullable `username`은 각각 고유하다. SQLite는 nullable 값 여러 건의 UNIQUE 인덱스를 허용하므로 닉네임 미지정 사용자는 복수 생성 가능하다.

`account_status` 기본값은 `ACTIVE`이며 `ACTIVE`, `INACTIVE`, `SUSPENDED`, `DELETED`만 허용하는 CHECK 제약을 둔다. `created_at`은 SQLite `CURRENT_TIMESTAMP`, `updated_at`은 Prisma `@updatedAt`으로 관리한다. 선택 컬럼은 `profile_image_url`, `last_login_at`, `deleted_at`이다.

## 인덱스
`idx_users_email`, `idx_users_status`, `idx_users_email_status`를 둔다. 이메일의 UNIQUE 인덱스도 로그인 조회를 지원하지만 PRD가 요청한 명시적 일반 인덱스도 별도로 유지한다.

## 사용 및 검증
배포는 `cd backend && DATABASE_URL='file:./dev.db' npx prisma migrate deploy`로 실행한다. 새 데이터베이스의 UUID는 DB 기본값이 아니라 Prisma Client의 `@default(uuid())`에서 생성된다. 이메일 형식 검증과 비밀번호 해싱은 애플리케이션 책임이며 DB 스키마는 `password_hash` 컬럼만 보장한다.

검증 테스트: `cd backend && npm run test:db`는 SQLite 메모리 DB에서 생성/기본값, 고유성, NOT NULL/CHECK, 인덱스를 확인한다.
