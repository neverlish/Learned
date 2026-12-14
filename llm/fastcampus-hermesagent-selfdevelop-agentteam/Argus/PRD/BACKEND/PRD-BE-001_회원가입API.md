# [PRD-BE-001] 회원가입 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-001 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-001
- **기능명**: 회원가입 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
사용자가 이메일과 비밀번호를 입력하여 Argus 서비스에 가입할 수 있는 API를 제공합니다.

### 1.3 기능 목적
- 새로운 사용자 계정 생성
- 이메일 중복 검증
- 비밀번호 보안 암호화

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-001-001 | 이메일/비밀번호로 회원가입 처리 | 필수 |
| P0 | REQ-BE-001-002 | 이메일 중복 검사 수행 | 필수 |
| P0 | REQ-BE-001-003 | 비밀번호 해시(암호화) 저장 | 필수 |
| P0 | REQ-BE-001-004 | 이메일 형식 검증 | 필수 |
| P1 | REQ-BE-001-005 | 비밀번호 복잡성 검사 | 중요 |
| P1 | REQ-BE-001-006 | 가입 환영 이메일 발송 | 선택 |
| P2 | REQ-BE-001-007 | 닉네임 설정 기능 | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | 비밀번호는 bcrypt로 해시 (rounds: 12) |
| 보안 | 이메일 노출 방지를 위한 응답 메시지 처리 |
| 성능 | 응답 시간 500ms 이내 |
| 보안 | Rate Limiting 적용 (분당 5회) |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-001-01: 회원가입
| 항목 | 내용 |
|------|------|
| API ID | API-BE-001-01 |
| Method | POST |
| Endpoint | /api/auth/register |
| 설명 | 신규 사용자 계정 생성 |

#### Request
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "username": "사용자명" // 선택
}
```

#### Response (성공 - 201 Created)
```json
{
  "success": true,
  "message": "회원가입이 완료되었습니다.",
  "data": {
    "user": {
      "id": "uuid",
      "email": "user@example.com",
      "username": "사용자명",
      "accountStatus": "ACTIVE"
    }
  }
}
```

#### Response (실패)
```json
// 400 Bad Request - 이메일 중복
{
  "success": false,
  "message": "이미 사용 중인 이메일입니다.",
  "errorCode": "EMAIL_DUPLICATE"
}

// 400 Bad Request - 비밀번호 조건 불충족
{
  "success": false,
  "message": "비밀번호는 8자 이상, 영문/숫자/특수문자 포함이 필요합니다.",
  "errorCode": "PASSWORD_WEAK"
}
```

#### 에러 코드
| HTTP Code | ErrorCode | 설명 |
|-----------|-----------|------|
| 400 | EMAIL_DUPLICATE | 이미 사용 중인 이메일 |
| 400 | EMAIL_INVALID | 잘못된 이메일 형식 |
| 400 | PASSWORD_WEAK | 비밀번호 조건 불충족 |
| 400 | USERNAME_DUPLICATE | 이미 사용 중인 닉네임 |
| 500 | INTERNAL_ERROR | 서버 내부 에러 |

### 3.2 비밀번호 정책
- 최소 길이: 8자
- 필수: 영문 대소문자 + 숫자
- 권장: 특수문자 포함
- 최대 길이: 128자

### 3.3 로그 플랜
| 이벤트 | 로그 레벨 | 내용 |
|--------|-----------|------|
| 회원가입 시도 | INFO | 이메일, IP |
| 회원가입 성공 | INFO | 사용자 ID |
| 회원가입 실패 | WARN | 실패 사유, IP |
| 이메일 중복 시도 | WARN | 이메일, IP, 시도 횟수 |

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[DBA] -->|users 테이블| B[BACKEND]
    C[FRONTEND] -->|가입 요청| B[BACKEND]
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-BE-001-001 | BACKEND | DBA | users 테이블 생성 요청 | 완료 |
| TASK-BE-001-002 | BACKEND | FRONTEND | 에러 코드 공유 | 대기 |

---

## 5. 구현 가이드

### 5.1 기술 스택
- Node.js + TypeScript
- Express.js
- Prisma ORM
- bcrypt (비밀번호 해시)

### 5.2 폴더 구조
```
src/
├── controllers/
│   └── auth.controller.ts
├── services/
│   └── auth.service.ts
├── validators/
│   └── auth.validator.ts
├── middleware/
│   └── rateLimit.middleware.ts
└── types/
    └── auth.types.ts
```

### 5.3 핵심 로직 (auth.service.ts)
```typescript
import bcrypt from 'bcrypt';
import { prisma } from '../lib/prisma';

const SALT_ROUNDS = 12;

export class AuthService {
  async register(data: RegisterDto) {
    // 1. 이메일 중복 검사
    const existingUser = await prisma.user.findUnique({
      where: { email: data.email }
    });
    if (existingUser) {
      throw new ConflictError('EMAIL_DUPLICATE');
    }

    // 2. 비밀번호 해시
    const passwordHash = await bcrypt.hash(data.password, SALT_ROUNDS);

    // 3. 사용자 생성
    const user = await prisma.user.create({
      data: {
        email: data.email,
        passwordHash,
        username: data.username || null,
        accountStatus: 'ACTIVE'
      },
      select: {
        id: true,
        email: true,
        username: true,
        accountStatus: true
      }
    });

    return { user };
  }
}
```

### 5.4 Rate Limiting 미들웨어
```typescript
import rateLimit from 'express-rate-limit';

export const registerRateLimit = rateLimit({
  windowMs: 60 * 1000, // 1분
  max: 5,
  message: '회원가입 시도가 너무 많습니다. 잠시 후 다시 시도해주세요.'
});
```

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-001-01 | 정상 회원가입 | 201 Created, 사용자 정보 반환 |
| TC-BE-001-02 | 닉네임 포함 회원가입 | 닉네임 포함된 사용자 정보 반환 |
| TC-BE-001-03 | Rate Limit 내 다중 시도 | 모두 정상 처리 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-001-E01 | 중복 이메일 가입 | 400, EMAIL_DUPLICATE |
| TC-BE-001-E02 | 잘못된 이메일 형식 | 400, EMAIL_INVALID |
| TC-BE-001-E03 | 약한 비밀번호 | 400, PASSWORD_WEAK |
| TC-BE-001-E04 | 필수 필드 누락 | 400, VALIDATION_ERROR |
| TC-BE-001-E05 | Rate Limit 초과 | 429, Too Many Requests |

---

## 7. 검수 기준
- [ ] API 정상 동작 (POST /api/auth/register)
- [ ] 이메일 중복 검사 동작
- [ ] 비밀번호 해시 저장 확인
- [ ] 에러 코드 정상 반환
- [ ] Rate Limiting 적용
- [ ] 로그 기록 확인
- [ ] 테스트 케이스 통과

---

## 8. 참고 자료
- bcrypt 공식문서: https://www.npmjs.com/package/bcrypt
- OWASP Password Storage: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
