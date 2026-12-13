# [PRD-DBA-002] TODO 테이블 설계

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | DBA |
| 기능 ID | PRD-DBA-002 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-DBA-002
- **기능명**: TODO 테이블 설계
- **담당 에이전트**: DBA

### 1.2 기능 설명
Argus의 핵심 기능인 TODO(할 일)를 저장하기 위한 테이블을 설계합니다.

### 1.3 기능 목적
- TODO 생성, 수정, 삭제, 완료 처리를 위한 데이터베이스 구조 확립
- 사용자별 TODO 분리 및 카테고리 연동 지원

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-DBA-002-001 | TODO 고유 ID (Primary Key) | 필수 |
| P0 | REQ-DBA-002-002 | 제목 저장 (Not Null) | 필수 |
| P0 | REQ-DBA-002-003 | 사용자 ID (Foreign Key) | 필수 |
| P0 | REQ-DBA-002-004 | 완료 상태 (Boolean) | 필수 |
| P0 | REQ-DBA-002-005 | 우선순위 (Low/Medium/High) | 필수 |
| P0 | REQ-DBA-002-006 | 마감일자 | 필수 |
| P1 | REQ-DBA-002-007 | 상세 설명 (내용) | 중요 |
| P1 | REQ-DBA-002-008 | 카테고리 ID (Foreign Key) | 중요 |
| P2 | REQ-DBA-002-009 | 완료 일시 | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 성능 | 사용자 ID + 완료 상태 인덱스 |
| 성능 | 마감일자 인덱스 |
| 무결성 | 사용자 ID Foreign Key 제약 |
| 무결성 | Soft Delete 지원 |

---

## 3. 상세 설계

### 3.1 데이터베이스 설계

#### 테이블명: todos

| 컬럼명 | 타입 | 제약조건 | 설명 | 기본값 |
|--------|------|----------|------|--------|
| id | TEXT | PK, NOT NULL | TODO 고유 ID (UUID) | uuid() |
| user_id | TEXT | FK, NOT NULL | 사용자 ID | - |
| title | TEXT | NOT NULL | TODO 제목 | - |
| description | TEXT | | 상세 설명 | NULL |
| is_completed | INTEGER | NOT NULL | 완료 여부 (0/1) | 0 |
| priority | TEXT | NOT NULL | 우선순위 | 'MEDIUM' |
| due_date | TEXT | | 마감일자 (YYYY-MM-DD) | NULL |
| category_id | TEXT | FK | 카테고리 ID | NULL |
| completed_at | DATETIME | | 완료 일시 | NULL |
| created_at | DATETIME | NOT NULL | 생성 일시 | CURRENT_TIMESTAMP |
| updated_at | DATETIME | NOT NULL | 수정 일시 | CURRENT_TIMESTAMP |
| deleted_at | DATETIME | | 삭제 일시 (Soft Delete) | NULL |

#### 우선순위 (priority) ENUM 값
- `LOW`: 낮음
- `MEDIUM`: 중간
- `HIGH`: 높음

### 3.2 ERD
```mermaid
erDiagram
    users ||--o{ todos : "has"
    categories ||--o{ todos : "belongs to"

    users {
        text id PK
        text email UK
        text password_hash
    }

    categories {
        text id PK
        text user_id FK
        text name
    }

    todos {
        text id PK
        text user_id FK
        text title
        text description
        integer is_completed
        text priority
        text due_date
        text category_id FK
        datetime completed_at
    }
```

### 3.3 인덱스 설계
```sql
-- 사용자 ID + 완료 상태 인덱스 (리스트 조회용)
CREATE INDEX idx_todos_user_completed ON todos(user_id, is_completed);

-- 마감일자 인덱스 (정렬용)
CREATE INDEX idx_todos_due_date ON todos(due_date);

-- 카테고리 ID 인덱스
CREATE INDEX idx_todos_category ON todos(category_id);

-- 우선순위 인덱스
CREATE INDEX idx_todos_priority ON todos(priority);

-- 복합 인덱스 (사용자 + 마감일자)
CREATE INDEX idx_todos_user_due ON todos(user_id, due_date);
```

### 3.4 제약조건
```sql
-- 우선순위 검증 (CHECK 제약조건)
CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH'))

-- 외래키 제약 (Prisma에서 자동 생성)
-- ON DELETE CASCADE: 사용자 삭제 시 TODO도 삭제
-- ON DELETE SET NULL: 카테고리 삭제 시 category_id를 NULL로 설정
```

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[DBA] -->|todos 스키마| B[BACKEND]
    B -->|데이터 요청| A
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-DBA-002-001 | BACKEND | DBA | 마이그레이션 스크립트 전달 | 완료 |
| TASK-DBA-002-002 | FRONTEND | DBA | 정렬 기능 협의 | 대기 |

---

## 5. 구현 가이드

### 5.1 기술 스택
- SQLite 3+
- Prisma ORM

### 5.2 Prisma Schema
```prisma
model Todo {
  id            String    @id @default(uuid())
  userId        String    @map("user_id")
  title         String
  description   String?
  isCompleted   Boolean   @default(false) @map("is_completed")
  priority      Priority  @default(MEDIUM)
  dueDate       DateTime? @map("due_date")
  categoryId    String?   @map("category_id")
  completedAt   DateTime? @map("completed_at")
  createdAt     DateTime  @default(now()) @map("created_at")
  updatedAt     DateTime  @updatedAt @map("updated_at")
  deletedAt     DateTime? @map("deleted_at")

  user          User      @relation(fields: [userId], references: [id], onDelete: Cascade)
  category      Category? @relation(fields: [categoryId], references: [id], onDelete: SetNull)

  @@index([userId, isCompleted])
  @@index([dueDate])
  @@index([categoryId])
  @@index([priority])
  @@index([userId, dueDate])
  @@map("todos")
}

enum Priority {
  LOW
  MEDIUM
  HIGH
}
```

### 5.3 마이그레이션 순서
1. users 테이블 생성 (선행)
2. categories 테이블 생성 (선행)
3. todos 테이블 생성
4. 외래키 제약 생성

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-DBA-002-01 | TODO 생성 | 레코드 생성 성공 |
| TC-DBA-002-02 | 사용자별 TODO 조회 | 해당 사용자 TODO만 반환 |
| TC-DBA-002-03 | 인덱스를 통한 빠른 조회 | 조회 성능 확인 |
| TC-DBA-002-04 | Soft Delete | deleted_at 설정, 레코드 유지 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-DBA-002-E01 | NULL 제목 입력 | NOT NULL 제약조건 위반 에러 |
| TC-DBA-002-E02 | 존재하지 않는 user_id | FK 제약조건 위반 에러 |
| TC-DBA-002-E03 | 잘못된 priority 값 | CHECK 제약조건 위반 에러 |

---

## 7. 검수 기준
- [ ] todos 테이블 생성 완료
- [ ] 모든 컬럼 타입/제약조건 적용
- [ ] 인덱스 생성 완료
- [ ] 외래키 제약조건 설정
- [ ] Prisma Schema 동기화 완료
- [ ] 마이그레이션 스크립트 생성
- [ ] 테스트 케이스 통과

---

## 8. 참고 자료
- SQLite Index Documentation: https://www.sqlite.org/lang_createindex.html
- Prisma SQLite Reference: https://www.prisma.io/docs/reference/databases/connector-sqlite
