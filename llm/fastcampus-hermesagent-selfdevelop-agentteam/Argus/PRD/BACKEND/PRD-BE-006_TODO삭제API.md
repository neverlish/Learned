# [PRD-BE-006] TODO 삭제 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-006 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-006
- **기능명**: TODO 삭제 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
사용자가 등록한 TODO를 삭제하는 API를 제공합니다.

### 1.3 기능 목적
- 불필요한 TODO 삭제
- Soft Delete로 데이터 보존

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-006-001 | TODO 삭제 (Soft Delete) | 필수 |
| P0 | REQ-BE-006-002 | 본인 TODO만 삭제 가능 | 필수 |
| P1 | REQ-BE-006-003 | 일괄 삭제 (다중) | 중요 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | JWT 인증 필수 |
| 보안 | 소유자 권한 확인 |
| 무결성 | Soft Delete (deleted_at) |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-006-01: TODO 삭제
| 항목 | 내용 |
|------|------|
| API ID | API-BE-006-01 |
| Method | DELETE |
| Endpoint | /api/todos/:id |
| 설명 | TODO 삭제 |

#### Response (성공 - 200 OK)
```json
{
  "success": true,
  "message": "TODO가 삭제되었습니다."
}
```

#### 에러 코드
| HTTP Code | ErrorCode | 설명 |
|-----------|-----------|------|
| 401 | UNAUTHORIZED | 인증되지 않음 |
| 403 | FORBIDDEN | 타 사용자 TODO |
| 404 | TODO_NOT_FOUND | TODO 없음 |

---

## 4. 구현 가이드

### 4.1 핵심 로직
```typescript
async delete(userId: string, todoId: string) {
  const todo = await prisma.todo.findFirst({
    where: { id: todoId, deletedAt: null }
  });

  if (!todo) throw new NotFoundError('TODO_NOT_FOUND');
  if (todo.userId !== userId) throw new ForbiddenError('FORBIDDEN');

  await prisma.todo.update({
    where: { id: todoId },
    data: { deletedAt: new Date() }
  });
}
```

---

## 5. 테스트 시나리오

| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-006-01 | 정상 삭제 | deleted_at 설정 |
| TC-BE-006-02 | 타인 TODO 삭제 | 403, FORBIDDEN |

---

## 6. 검수 기준
- [ ] API 정상 동작 (DELETE /api/todos/:id)
- [ ] Soft Delete 동작
- [ ] 소유자 권한 확인
