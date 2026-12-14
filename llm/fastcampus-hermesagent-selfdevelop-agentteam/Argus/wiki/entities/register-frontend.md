---
title: 회원가입 화면과 API 연동 계약
created: 2026-12-13
updated: 2026-12-13
type: entity
tags: [frontend, api-contract]
sources: [PRD/FRONTEND/PRD-FE-001_회원가입화면.md, wiki/entities/register-api.md]
confidence: high
---

# 회원가입 화면과 API 연동 계약

## 화면과 입력 검증
- `/register`에서 이메일, 비밀번호, 비밀번호 확인, 선택 닉네임과 이용약관 동의를 제공한다.
- 이메일 형식과 비밀번호 일치 여부는 입력 중 안내한다. 비밀번호 강도 표시와 표시/숨김 토글을 제공한다.
- 서버 계약과 일치하도록 비밀번호는 8~128자, 영문 대소문자 및 숫자 포함으로 검증한다. 닉네임은 비어 있지 않을 때에만 요청에 포함한다.
- 약관 미동의 시 API를 호출하지 않는다. 키보드 폼 제출, 모바일 반응형 배치, 요청 중 진행 표시 및 중복 제출 방지를 지원한다.

## API 연동
- `POST /api/auth/register`에 JSON `{ email, password, username? }`를 전송한다.
- 성공 HTTP 201 응답에서는 `data.user.id`가 확인된 뒤 성공 안내를 표시하고 로그인 화면으로 이동할 수 있게 한다. 가입 응답으로 인증 토큰을 저장하지 않는다.
- 서버는 `errorCode`를 사용한다. `EMAIL_INVALID`, `EMAIL_DUPLICATE`, `USERNAME_DUPLICATE`, `PASSWORD_WEAK`, `VALIDATION_ERROR`, `RATE_LIMITED`를 사용자가 이해할 수 있는 한국어 안내로 변환한다.
- 네트워크 오류에는 재시도 가능한 안내를 표시하며 요청 실패 응답이나 세부 내부 오류를 그대로 신뢰해 화면에 노출하지 않는다.

## 문서 간 주의 사항
- 기존 FE PRD의 비밀번호 요구는 영문+숫자라고 요약되어 있지만, 백엔드 계약은 대소문자 각각과 숫자를 요구한다. 실행 계약의 불일치를 방지하기 위해 화면은 백엔드 계약을 따른다.
- 약관 동의 UI가 있지만 약관 본문은 별도 정책 문서가 준비될 때까지 안내 화면으로 연결한다. 실제 약관 문구를 확정·게시하는 것은 이 화면 구현 범위에 포함하지 않는다.
