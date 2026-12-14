---
title: 로그인 API 계약
created: 2026-12-13
updated: 2026-12-13
type: entity
tags: [backend, api-contract]
sources: [PRD/BACKEND/PRD-BE-002_로그인API.md]
confidence: high
---

# 로그인 API 계약

## 엔드포인트
- `POST /api/auth/login`; JSON 필수값은 `email`, `password`.
- 성공은 HTTP 200, `data.user`에는 id/email/username만 포함하고 `data.tokens`에는 accessToken과 900초 만료값을 반환한다.
- Refresh JWT는 응답 본문에 노출하지 않고 `refreshToken` HttpOnly, SameSite=Strict 쿠키로 설정한다. 경로 `/api/auth`, 최대 수명 7일, production에서 Secure.

## 인증·계정 상태
- 이메일로 User를 조회하고 bcrypt로 passwordHash를 비교한다. 없는 이메일과 불일치 비밀번호는 동일한 HTTP 401 `INVALID_CREDENTIALS` 응답을 쓴다.
- `deletedAt` 또는 DELETED는 403 `ACCOUNT_DELETED`; INACTIVE는 403 `ACCOUNT_INACTIVE`; SUSPENDED는 403 `ACCOUNT_SUSPENDED`.
- Access JWT는 `JWT_SECRET`, Refresh JWT는 `JWT_REFRESH_SECRET` 환경변수로 서명한다. 토큰에는 sub/type을 담고 각각 15분/7일 후 만료한다. 비밀값 누락은 내부 오류로 처리한다.
- 정상 로그인 시 `lastLoginAt`을 갱신한다. 비밀번호/해시는 로그나 응답에 기록하지 않는다.
- 로그인 시도는 INFO(이메일/IP/User-Agent), 성공은 INFO(사용자 ID/IP), 실패는 WARN(이메일/IP/실패 사유)로 기록한다. 로그에는 비밀번호나 해시를 포함하지 않는다.
- 로그인 시도는 IP 기준 분당 5회 제한, 초과 시 429 `TOO_MANY_ATTEMPTS`.

## 프론트엔드 연동
- 로그인 폼은 `POST /api/auth/login`에 JSON `{ email, password }`를 보내며 쿠키 수신을 위해 `credentials: include`를 사용한다.
- 성공 응답의 `data.tokens.accessToken`은 Remember Me 선택 시 `localStorage`, 미선택 시 `sessionStorage`에 저장한다. Refresh Token은 클라이언트에서 읽거나 저장하지 않고 서버의 HttpOnly 쿠키로만 관리한다.
- 실패 응답의 `message`를 화면에 표시하며 네트워크 오류는 재시도할 수 있도록 오류 안내 후 제출을 다시 활성화한다.

## 검증
`cd backend && npm run test:api`는 회원가입 및 로그인 API 테스트를 실행한다. 로그인 테스트는 실제 SQLite·Prisma에서 성공/실패 계정별 HTTP/errorCode, JWT 서명·클레임·만료, 운영 Secure 쿠키 속성, `lastLoginAt`, 민감정보 없는 실패 로그를 확인한다. `npm run test:db`는 DB 스키마 회귀 검증을 수행한다. Rate limit 기본 저장소는 프로세스 메모리이므로 다중 인스턴스 배포 전 공유 저장소가 필요하다.
