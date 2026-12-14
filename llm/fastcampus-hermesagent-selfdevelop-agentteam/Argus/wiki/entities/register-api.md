---
title: 회원가입 API 계약
created: 2026-12-13
updated: 2026-12-13
type: entity
tags: [backend, api-contract]
sources: [PRD/BACKEND/PRD-BE-001_회원가입API.md]
confidence: high
---

# 회원가입 API 계약

## 엔드포인트
- `POST /api/auth/register`
- 요청 JSON: 필수 `email`, `password`; 선택 `username`.
- 성공: HTTP 201, `success`, 한글 `message`, `data.user`에 `id`, `email`, `username`, `accountStatus`만 반환한다. 해시/비밀번호는 응답에 포함하지 않는다.

## 검증 및 오류
- 이메일 형식 오류는 HTTP 400 `EMAIL_INVALID`; 필수 필드 오류는 `VALIDATION_ERROR`.
- 비밀번호는 8~128자, 영문 대소문자 및 숫자를 요구하며 해시는 bcrypt cost 12로 저장한다. 특수문자는 PRD 상세 정책상 권장 항목이므로 필수로 강제하지 않는다.
- 중복 이메일은 HTTP 400 `EMAIL_DUPLICATE`, 중복 닉네임은 HTTP 400 `USERNAME_DUPLICATE`.
- 서버 예외는 세부 내용을 노출하지 않고 HTTP 500 `INTERNAL_ERROR`.
- IP 기준 분당 5회 초과는 HTTP 429를 반환한다. 기본 rate-limit 저장소는 프로세스 메모리이므로 다중 인스턴스 배포에는 공유 저장소 구성이 필요하다.

## 구현 및 실행
`backend/src/app.js`는 테스트 가능한 Express 앱을 제공하고 `backend/src/server.js`는 Prisma 연결로 서버를 시작한다. `cd backend && npm start`로 실행한다. 로컬/다중 인스턴스에서 `trust proxy`를 임의 활성화하지 말고, 프록시 토폴로지에 맞춰 IP 식별을 설정한다.

검증 명령은 `cd backend && npm run test:api` 및 `npm run test:db`이다.
