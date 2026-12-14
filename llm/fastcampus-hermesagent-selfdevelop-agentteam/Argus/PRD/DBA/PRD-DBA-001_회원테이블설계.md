# [PRD-DBA-001] 회원 테이블 설계

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | DBA |
| 기능 ID | PRD-DBA-001 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-DBA-001
- **기능명**: 회원 테이블 설계
- **담당 에이전트**: DBA

### 1.2 기능 설명
Argus 서비스의 회원 정보를 저장하기 위한 사용자 테이블을 설계합니다.

### 1.3 기능 목적
- 사용자 인증 및 개인정보 관리를 위한 데이터베이스 구조 확립
- 향후 확장 가능한 유연한 스키마 설계

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-DBA-001-001 | 사용자 고유 ID (Primary Key) 자동 생성 | 필수 |
| P0 | REQ-DBA-001-002 | 이메일 주소 저장 (Unique, Not Null) | 필수 |
| P0 | REQ-DBA-001-003 | 비밀번호 해시 저장 (Not Null) | 필수 |
| P0 | REQ-DBA-001-004 | 계정 생성/수정 일자 추적 | 필수 |
| P1 | REQ-DBA-001-005 | 사용자명 (닉네임) 저장 | 중요 |
| P1 | REQ-DBA-001-006 | 계정 상태 (활성/비활성/탈퇴) 관리 | 중요 |
| P2 | REQ-DBA-001-007 | 프로필 이미지 URL | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | 비밀번호는 반드시 해시(암호화)하여 저장 |
| 보안 | 이메일은 Unique 제약조건으로 중복 가입 방지 |
| 성능 | 이메일 컬럼에 인덱스 생성 |
| 성능 | 계정 상태 컬럼에 인덱스 생성 |

---

## 3. 상세 설계

### 3.1 데이터베이스 설계

#### 테이블명: users

| 컬럼명 | 타입 | 제약조건 | 설명 | 기본값 |
|--------|------|----------|------|--------|
| id | TEXT | PK, NOT NULL | 사용자 고유 ID (UUID) | uuid() |
| email | TEXT | UNIQUE, NOT NULL | 이메일 주소 | - |
| password_hash | TEXT | NOT NULL | 비밀번호 해시값 | - |
| username | TEXT | UNIQUE | 사용자 닉네임 | NULL |
| profile_image_url | TEXT | | 프로필 이미지 URL | NULL |
| account_status | TEXT | NOT NULL | 계정 상태 | 'ACTIVE' |
| last_login_at | DATETIME | | 마지막 로그인 일시 | NULL |
| created_at | DATETIME | NOT NULL | 계정 생성 일시 | CURRENT_TIMESTAMP |
| updated_at | DATETIME | NOT NULL | 정보 수정 일시 | CURRENT_TIMESTAMP |
| deleted_at | DATETIME | | 탈퇴 일시 (Soft Delete) | NULL |

#### 계정 상태 (account_status) ENUM 값
- `ACTIVE`: 활성 상태
- `INACTIVE`: 비활성 상태
- `SUSPENDED`: 정지 상태
- `DELETED`: 탈퇴 상태

### 3.2 인덱스 설계
```sql
-- 이메일 인덱스 (로그인 조회용)
CREATE INDEX idx_users_email ON users(email);

-- 계정 상태 인덱스
CREATE INDEX idx_users_status ON users(account_status);
```

### 3.3 제약조건
```sql
-- 계정 상태 검증 (CHECK 제약조건)
CHECK (account_status IN ('ACTIVE', 'INACTIVE', 'SUSPENDED', 'DELETED'))

-- Note: 이메일 형식 검증은 애플리케이션 레벨에서 수행 (정규식)
```

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[DBA] -->|Schema 제공| B[BACKEND]
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-DBA-001-001 | BACKEND | DBA | 마이그레이션 스크립트 전달 | 완료 |
| TASK-DBA-001-002 | FRONTEND | DBA | 이메일 중복 검증 API 협의 | 대기 |

---

## 5. 구현 가이드

### 5.1 기술 스택
- SQLite 3+
- Prisma ORM

### 5.2 Prisma Schema
```prisma
model User {
  id               String        @id @default(uuid())
  email            String        @unique
  passwordHash     String        @map("password_hash")
  username         String?       @unique
  profileImageUrl  String?       @map("profile_image_url")
  accountStatus    AccountStatus @default(ACTIVE) @map("account_status")
  lastLoginAt      DateTime?     @map("last_login_at")
  createdAt        DateTime      @default(now()) @map("created_at")
  updatedAt        DateTime      @updatedAt @map("updated_at")
  deletedAt        DateTime?     @map("deleted_at")

  todos            Todo[]
  categories       Category[]

  @@index([email])
  @@index([accountStatus])
  @@index([email, accountStatus])
  @@map("users")
}

enum AccountStatus {
  ACTIVE
  INACTIVE
  SUSPENDED
  DELETED
}
```

### 5.3 마이그레이션 순서
1. Prisma Schema 반영
2. 마이그레이션 생성: `npx prisma migrate dev --name create_users_table`
3. 데이터베이스 반영 확인

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-DBA-001-01 | 정상 사용자 생성 | 레코드 생성 성공, ID 자동 부여 |
| TC-DBA-001-02 | 동일 이메일 중복 생성 | Unique 제약조건 위반 에러 |
| TC-DBA-001-03 | 이메일 인덱스 조회 | 빠른 조회 성능 확인 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-DBA-001-E01 | NULL 이메일 입력 | NOT NULL 제약조건 위반 에러 |
| TC-DBA-001-E02 | 잘못된 이메일 형식 | 애플리케이션 검증 에러 |
| TC-DBA-001-E03 | 중복 이메일 생성 | UNIQUE 제약조건 위반 에러 |

---

## 7. 검수 기준
- [ ] users 테이블 생성 완료
- [ ] 모든 컬럼 타입/제약조건 적용
- [ ] 인덱스 생성 완료
- [ ] Prisma Schema 동기화 완료
- [ ] 마이그레이션 스크립트 생성
- [ ] 테스트 케이스 통과

---

## 8. 참고 자료
- SQLite 공식문서: https://www.sqlite.org/docs.html
- Prisma SQLite Reference: https://www.prisma.io/docs/reference/databases/connector-sqlite
- Prisma Schema Reference: https://www.prisma.io/docs/reference/api-reference/prisma-schema-reference
