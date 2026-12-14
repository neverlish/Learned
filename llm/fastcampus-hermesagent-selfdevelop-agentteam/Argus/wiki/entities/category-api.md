---
title: 카테고리 API 계약
created: 2026-12-13
updated: 2026-12-13
type: entity
tags: [backend, api-contract]
sources: [PRD/BACKEND/PRD-BE-008_카테고리API.md, entities/categories-table.md]
confidence: high
---

# 카테고리 API 계약

## 공통 인증 및 사용자 격리
- 모든 `/api/categories` 요청은 `Authorization: Bearer <access token>`을 요구한다. `JWT_SECRET`으로 서명과 만료를 검증하고 `type=access`, `sub` 사용자 ID를 확인한다. 인증 누락/실패는 HTTP 401 `UNAUTHORIZED`다.
- 조회·수정·삭제는 인증된 사용자의 활성 카테고리만 대상으로 한다. 타 사용자 리소스 수정·삭제는 403 `FORBIDDEN`, 없거나 soft-delete된 ID는 404 `CATEGORY_NOT_FOUND`다.

## 엔드포인트
- `POST /api/categories`: JSON `{name, color?}`. 공백만 있는 이름을 거부하며 이름 앞뒤 공백을 제거한다. 색상은 생략/`null` 또는 `#RRGGBB`만 허용한다. 성공은 201, `{success,message,data:{category:{id,name,color}}}`.
- `GET /api/categories`: 활성 카테고리만 생성 순으로 반환한다. 각 항목은 `{id,name,color,todoCount}`이며 `todoCount`는 삭제되지 않은 TODO 수다.
- `PUT /api/categories/:id`: `{name?,color?}` 중 하나 이상을 받는다. `color:null`은 색상 제거를 뜻한다. 성공은 200, `{success,message,data:{category:{id,name,color}}}`.
- `DELETE /api/categories/:id`: TODO의 `categoryId`를 `null`로 만들고 카테고리를 `deletedAt`으로 표시하는 작업을 단일 트랜잭션으로 수행한다. 성공은 `{success:true,message}`다.

## 오류와 제약
- 잘못된 색상은 HTTP 400 `INVALID_COLOR`, 사용자 내 이름 중복은 HTTP 400 `NAME_DUPLICATE`, 본문 누락/빈 이름/수정 항목 없음은 HTTP 400 `VALIDATION_ERROR`다.
- `idx_categories_user_name`은 사용자별 이름 조회를 지원하는 일반 인덱스다. 부분 유니크 인덱스 `idx_categories_user_name_active`는 `deleted_at IS NULL`인 행만 사용자별 이름 중복을 방지한다. 삭제된 이름은 같은 사용자가 재사용할 수 있다.
- 검증: `cd backend && npm run test:api`에서 실제 SQLite 기반 카테고리 생성·중복·색상·인증·격리·조회·수정·삭제 및 TODO 연결 해제를 검사한다.
