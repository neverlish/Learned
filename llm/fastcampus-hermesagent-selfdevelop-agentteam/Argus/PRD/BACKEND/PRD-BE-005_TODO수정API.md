# [PRD-BE-005] TODO 수정 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-005 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-005
- **기능명**: TODO 수정 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
사용자가 등록한 TODO의 내용을 수정하는 API를 제공합니다.

### 1.3 기능 목적
- TODO 제목, 설명, 우선순위, 마감일자 변경
- 카테고리 변경 지원

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-005-001 | TODO 제목 수정 | 필수 |
| P0 | REQ-BE-005-002 | 본인 TODO만 수정 가능 | 필수 |
| P0 | REQ-BE-005-003 | 우선순위 변경 | 필수 |
| P0 | REQ-BE-005-004 | 마감일자 변경 | 필수 |
| P1 | REQ-BE-005-005 | 상세 설명 수정 | 중요 |
| P1 | REQ-BE-005-006 | 카테고리 변경 | 중요 |
| P2 | REQ-BE-005-007 | 부분 수정 (Patch) | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | JWT 인증 필수 |
| 보안 | 소유자 권한 확인 |
| 무결성 | updated_at 자동 갱신 |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-005-01: TODO 수정
| 항목 | 내용 |
|------|------|
| API ID | API-BE-005-01 |
| Method | PUT / PATCH |
| Endpoint | /api/todos/:id |
| 설명 | TODO 수정 |

#### Request
```json
{
  "title": "프로젝트 문서 작성 (수정)",
  "description": "Argus 프로젝트 PRD 작성 및 검토",
  "priority": "MEDIUM",
  "dueDate": "2026-07-10",
  "categoryId": "new-category-uuid"
}
```

#### Response (성공 - 200 OK)
```json
{
  "success": true,
  "message": "TODO가 수정되었습니다.",
  "data": {
    "todo": {
      "id": "todo-uuid",
      "title": "프로젝트 문서 작성 (수정)",
      "description": "Argus 프로젝트 PRD 작성 및 검토",
      "isCompleted": false,
      "priority": "MEDIUM",
      "dueDate": "2026-07-10",
      "category": {
        "id": "new-category-uuid",
        "name": "개인"
      },
      "updatedAt": "2026-06-30T12:00:00Z"
    }
  }
}
```

#### 에러 코드
| HTTP Code | ErrorCode | 설명 |
|-----------|-----------|------|
| 400 | TITLE_REQUIRED | 제목 필수 (PUT 시) |
| 400 | TITLE_TOO_LONG | 제목 200자 초과 |
| 400 | CATEGORY_NOT_FOUND | 카테고리 없음 |
| 401 | UNAUTHORIZED | 인증되지 않음 |
| 403 | FORBIDDEN | 타 사용자 TODO |
| 404 | TODO_NOT_FOUND | TODO 없음 |

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[FRONTEND] -->|수정 요청| B[BACKEND]
    B -->|데이터 갱신| A
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-BE-005-001 | FRONTEND | BACKEND | 낙관적 잠금 협의 | 대기 |

---

## 5. 구현 가이드

### 5.1 핵심 로직
```typescript
async update(userId: string, todoId: string, data: UpdateTodoDto) {
  // 1. TODO 존재 및 권한 확인
  const todo = await prisma.todo.findFirst({
    where: { id: todoId, deletedAt: null }
  });

  if (!todo) throw new NotFoundError('TODO_NOT_FOUND');
  if (todo.userId !== userId) throw new ForbiddenError('FORBIDDEN');

  // 2. 카테고리 확인
  if (data.categoryId) {
    const category = await prisma.category.findFirst({
      where: { id: data.categoryId, userId }
    });
    if (!category) throw new NotFoundError('CATEGORY_NOT_FOUND');
  }

  // 3. 수정
  const updated = await prisma.todo.update({
    where: { id: todoId },
    data: {
      ...(data.title !== undefined && { title: data.title }),
      ...(data.description !== undefined && { description: data.description }),
      ...(data.priority !== undefined && { priority: data.priority }),
      ...(data.dueDate !== undefined && { dueDate: data.dueDate ? new Date(data.dueDate) : null }),
      ...(data.categoryId !== undefined && { categoryId: data.categoryId })
    },
    include: { category: true }
  });

  return { todo: updated };
}
```

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-005-01 | 제목 수정 | 제목 변경됨 |
| TC-BE-005-02 | 우선순위 변경 | priority 변경됨 |
| TC-BE-005-03 | 카테고리 변경 | category 변경됨 |
| TC-BE-005-04 | updated_at 갱신 | 현재 시각으로 갱신 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-005-E01 | 타 사용자 TODO 수정 | 403, FORBIDDEN |
| TC-BE-005-E02 | 존재하지 않는 TODO | 404, TODO_NOT_FOUND |

---

## 7. 검수 기준
- [ ] API 정상 동작 (PUT/PATCH /api/todos/:id)
- [ ] 소유자 권한 확인
- [ ] updated_at 자동 갱신
- [ ] 테스트 케이스 통과
