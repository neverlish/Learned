# [PRD-BE-002] 로그인 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-002 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-002
- **기능명**: 로그인 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
사용자가 이메일과 비밀번호로 Argus 서비스에 로그인하여 인증 토큰을 발급받습니다.

### 1.3 기능 목적
- 사용자 인증 처리
- JWT 토큰 발급
- 로그인 기록 추적

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-002-001 | 이메일/비밀번호로 인증 | 필수 |
| P0 | REQ-BE-002-002 | JWT Access Token 발급 | 필수 |
| P0 | REQ-BE-002-003 | JWT Refresh Token 발급 | 필수 |
| P0 | REQ-BE-002-004 | 탈퇴 계정 로그인 차단 | 필수 |
| P0 | REQ-BE-002-005 | 비활성 계정 로그인 차단 | 필수 |
| P1 | REQ-BE-002-006 | 마지막 로그인 일시 갱신 | 중요 |
| P2 | REQ-BE-002-007 | 로그인 실패 횟수 제한 | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | JWT Secret Key 환경변수 관리 |
| 보안 | 비밀번호 해시 비교 (bcrypt) |
| 보안 | Refresh Token은 HttpOnly Cookie |
| 보안 | Token 만료 설정 (Access: 15분, Refresh: 7일) |
| 성능 | 응답 시간 300ms 이내 |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-002-01: 로그인
| 항목 | 내용 |
|------|------|
| API ID | API-BE-002-01 |
| Method | POST |
| Endpoint | /api/auth/login |
| 설명 | 이메일/비밀번호로 로그인 |

#### Request
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

#### Response (성공 - 200 OK)
```json
{
  "success": true,
  "message": "로그인이 완료되었습니다.",
  "data": {
    "user": {
      "id": "uuid",
      "email": "user@example.com",
      "username": "사용자명"
    },
    "tokens": {
      "accessToken": "eyJhbGciOiJIUzI1NiIs...",
      "expiresIn": 900
    }
  }
}
```

#### Set-Cookie Headers
```
Set-Cookie: refreshToken=eyJhbGciOiJIUzI1NiIs...; HttpOnly; Secure; SameSite=Strict; Path=/api/auth; Max-Age=604800
```

#### Response (실패)
```json
// 401 Unauthorized - 잘못된 비밀번호
{
  "success": false,
  "message": "이메일 또는 비밀번호가 올바르지 않습니다.",
  "errorCode": "INVALID_CREDENTIALS"
}

// 403 Forbidden - 비활성/탈퇴 계정
{
  "success": false,
  "message": "접근할 수 없는 계정입니다.",
  "errorCode": "ACCOUNT_INACTIVE"
}
```

#### 에러 코드
| HTTP Code | ErrorCode | 설명 |
|-----------|-----------|------|
| 400 | VALIDATION_ERROR | 필수 필드 누락 |
| 401 | INVALID_CREDENTIALS | 이메일 또는 비밀번호 불일치 |
| 403 | ACCOUNT_INACTIVE | 비활성 계정 |
| 403 | ACCOUNT_DELETED | 탈퇴 계정 |
| 403 | ACCOUNT_SUSPENDED | 정지 계정 |
| 429 | TOO_MANY_ATTEMPTS | 로그인 시도 초과 |
| 500 | INTERNAL_ERROR | 서버 내부 에러 |

### 3.2 JWT 토큰 명세

#### Access Token Payload
```json
{
  "sub": "user_uuid",
  "email": "user@example.com",
  "type": "access",
  "iat": 1680000000,
  "exp": 1680000900
}
```

#### Refresh Token Payload
```json
{
  "sub": "user_uuid",
  "type": "refresh",
  "iat": 1680000000,
  "exp": 1680604800
}
```

### 3.3 로그 플랜
| 이벤트 | 로그 레벨 | 내용 |
|--------|-----------|------|
| 로그인 시도 | INFO | 이메일, IP, User-Agent |
| 로그인 성공 | INFO | 사용자 ID, IP |
| 로그인 실패 | WARN | 이메일, IP, 실패 사유 |
| 의심스러운 활동 | WARN | 동일 IP에서 다중 실패 |

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[DBA] -->|users 테이블 조회| B[BACKEND]
    C[FRONTEND] -->|로그인 요청| B[BACKEND]
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-BE-002-001 | BACKEND | DBA | last_login_at 컬럼 필요성 확인 | 완료 |
| TASK-BE-002-002 | BACKEND | FRONTEND | 토큰 저장 방식 공유 | 대기 |

---

## 5. 구현 가이드

### 5.1 기술 스택
- jsonwebtoken (JWT)
- bcrypt
- Prisma ORM

### 5.2 핵심 로직 (auth.service.ts)
```typescript
import bcrypt from 'bcrypt';
import jwt from 'jsonwebtoken';
import { prisma } from '../lib/prisma';

const ACCESS_TOKEN_EXPIRY = '15m';
const REFRESH_TOKEN_EXPIRY = '7d';

export class AuthService {
  async login(credentials: LoginDto) {
    // 1. 사용자 조회
    const user = await prisma.user.findUnique({
      where: { email: credentials.email }
    });

    // 2. 사용자 존재 확인
    if (!user || user.deletedAt) {
      throw new UnauthorizedError('INVALID_CREDENTIALS');
    }

    // 3. 계정 상태 확인
    if (user.accountStatus !== 'ACTIVE') {
      throw new ForbiddenError('ACCOUNT_INACTIVE');
    }

    // 4. 비밀번호 검증
    const isValid = await bcrypt.compare(
      credentials.password,
      user.passwordHash
    );
    if (!isValid) {
      throw new UnauthorizedError('INVALID_CREDENTIALS');
    }

    // 5. 마지막 로그인 갱신
    await prisma.user.update({
      where: { id: user.id },
      data: { lastLoginAt: new Date() }
    });

    // 6. 토큰 생성
    const accessToken = this.generateAccessToken(user);
    const refreshToken = this.generateRefreshToken(user);

    return {
      user: {
        id: user.id,
        email: user.email,
        username: user.username
      },
      tokens: {
        accessToken,
        expiresIn: 900 // 15분
      },
      refreshToken
    };
  }

  private generateAccessToken(user: User): string {
    return jwt.sign(
      {
        sub: user.id,
        email: user.email,
        type: 'access'
      },
      process.env.JWT_SECRET!,
      { expiresIn: ACCESS_TOKEN_EXPIRY }
    );
  }

  private generateRefreshToken(user: User): string {
    return jwt.sign(
      {
        sub: user.id,
        type: 'refresh'
      },
      process.env.JWT_REFRESH_SECRET!,
      { expiresIn: REFRESH_TOKEN_EXPIRY }
    );
  }
}
```

### 5.3 Controller (auth.controller.ts)
```typescript
import { Request, Response } from 'express';
import { AuthService } from '../services/auth.service';

export class AuthController {
  async login(req: Request, res: Response) {
    const result = await authService.login(req.body);

    // Refresh Token을 HttpOnly Cookie에 저장
    res.cookie('refreshToken', result.refreshToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === 'production',
      sameSite: 'strict',
      path: '/api/auth',
      maxAge: 7 * 24 * 60 * 60 * 1000 // 7일
    });

    res.json({
      success: true,
      message: '로그인이 완료되었습니다.',
      data: {
        user: result.user,
        tokens: {
          accessToken: result.tokens.accessToken,
          expiresIn: result.tokens.expiresIn
        }
      }
    });
  }
}
```

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-002-01 | 정상 로그인 | 200 OK, 토큰 발급 |
| TC-BE-002-02 | Refresh Token 쿠키 확인 | HttpOnly, Secure 속성 |
| TC-BE-002-03 | last_login_at 갱신 | DB에 현재 시각 저장 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-002-E01 | 존재하지 않는 이메일 | 401, INVALID_CREDENTIALS |
| TC-BE-002-E02 | 잘못된 비밀번호 | 401, INVALID_CREDENTIALS |
| TC-BE-002-E03 | 탈퇴 계정 로그인 | 403, ACCOUNT_INACTIVE |
| TC-BE-002-E04 | 비활성 계정 | 403, ACCOUNT_INACTIVE |
| TC-BE-002-E05 | 정지 계정 | 403, ACCOUNT_SUSPENDED |

---

## 7. 검수 기준
- [ ] API 정상 동작 (POST /api/auth/login)
- [ ] JWT Access Token 발급
- [ ] JWT Refresh Token 발급 (HttpOnly Cookie)
- [ ] 비밀번호 검증 동작
- [ ] 계정 상태별 차단 동작
- [ ] last_login_at 갱신 확인
- [ ] 테스트 케이스 통과

---

## 8. 참고 자료
- JWT Best Practices: https://datatracker.ietf.org/doc/html/rfc8725
- OWASP Authentication Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
