# [PRD-DBA-003] 카테고리 테이블 설계

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | DBA |
| 기능 ID | PRD-DBA-003 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-DBA-003
- **기능명**: 카테고리 테이블 설계
- **담당 에이전트**: DBA

### 1.2 기능 설명
TODO를 분류하기 위한 카테고리를 저장하는 테이블을 설계합니다.

### 1.3 기능 목적
- 사용자별 카테고리 관리
- TODO와 카테고리 연동

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-DBA-003-001 | 카테고리 고유 ID (PK) | 필수 |
| P0 | REQ-DBA-003-002 | 사용자 ID (FK) | 필수 |
| P0 | REQ-DBA-003-003 | 카테고리명 (Not Null) | 필수 |
| P0 | REQ-DBA-003-004 | 색상 코드 | 중요 |
| P1 | REQ-DBA-003-005 | 사용자별 이름 중복 방지 | 중요 |

---

## 3. 상세 설계

### 3.1 테이블명: categories

| 컬럼명 | 타입 | 제약조건 | 설명 | 기본값 |
|--------|------|----------|------|--------|
| id | TEXT | PK, NOT NULL | 카테고리 ID (UUID) | uuid() |
| user_id | TEXT | FK, NOT NULL | 사용자 ID | - |
| name | TEXT | NOT NULL | 카테고리명 | - |
| color | TEXT | | 색상 코드 (#RRGGBB) | NULL |
| created_at | DATETIME | NOT NULL | 생성 일시 | CURRENT_TIMESTAMP |
| updated_at | DATETIME | NOT NULL | 수정 일시 | CURRENT_TIMESTAMP |
| deleted_at | DATETIME | | 삭제 일시 | NULL |

### 3.2 인덱스
```sql
-- 사용자 + 이름 복합 유니크 인덱스
CREATE UNIQUE INDEX idx_categories_user_name ON categories(user_id, name);

-- 사용자 ID 인덱스
CREATE INDEX idx_categories_user ON categories(user_id);
```

### 3.3 Prisma Schema
```prisma
model Category {
  id        String   @id @default(uuid())
  userId    String   @map("user_id")
  name      String
  color     String?
  createdAt DateTime @default(now()) @map("created_at")
  updatedAt DateTime  @updatedAt @map("updated_at")
  deletedAt DateTime? @map("deleted_at")

  user      User     @relation(fields: [userId], references: [id], onDelete: Cascade)
  todos     Todo[]

  @@unique([userId, name])
  @@index([userId])
  @@map("categories")
}
```

---

## 4. 검수 기준
- [ ] categories 테이블 생성
- [ ] 복합 유니크 인덱스
- [ ] 외래키 제약조건
