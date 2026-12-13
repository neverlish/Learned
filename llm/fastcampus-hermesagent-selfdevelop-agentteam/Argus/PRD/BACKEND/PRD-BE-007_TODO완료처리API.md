# [PRD-BE-007] TODO 완료 처리 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-007 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-007
- **기능명**: TODO 완료 처리 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
TODO의 완료 상태를 토글(완료/미완료)하는 API를 제공합니다.

### 1.3 기능 목적
- TODO 완료 표시
- 완료 일시 자동 기록

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-007-001 | 완료 상태 토글 | 필수 |
| P0 | REQ-BE-007-002 | 완료 시 completed_at 기록 | 필수 |
| P0 | REQ-BE-007-003 | 미완료 시 completed_at 초기화 | 필수 |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-007-01: 완료 토글
| 항목 | 내용 |
|------|------|
| API ID | API-BE-007-01 |
| Method | PATCH |
| Endpoint | /api/todos/:id/toggle |
| 설명 | 완료 상태 토글 |

#### Response (완료 - 200 OK)
```json
{
  "success": true,
  "message": "TODO를 완료했습니다.",
  "data": {
    "todo": {
      "id": "todo-uuid",
      "isCompleted": true,
      "completedAt": "2026-06-30T15:00:00Z"
    }
  }
}
```

---

## 4. 구현 가이드

### 4.1 핵심 로직
```typescript
async toggle(userId: string, todoId: string) {
  const todo = await prisma.todo.findFirst({
    where: { id: todoId, deletedAt: null }
  });

  if (!todo) throw new NotFoundError('TODO_NOT_FOUND');
  if (todo.userId !== userId) throw new ForbiddenError('FORBIDDEN');

  const newStatus = !todo.isCompleted;

  const updated = await prisma.todo.update({
    where: { id: todoId },
    data: {
      isCompleted: newStatus,
      completedAt: newStatus ? new Date() : null
    }
  });

  return { todo: updated };
}
```

---

## 5. 검수 기준
- [ ] 토글 동작
- [ ] completed_at 기록/초기화
