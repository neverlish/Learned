# [PRD-BE-004] TODO 조회 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-004 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-004
- **기능명**: TODO 조회 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
사용자가 등록한 TODO 목록을 조회하고, 단일 TODO 상세 정보를 가져오는 API를 제공합니다.

### 1.3 기능 목적
- 사용자의 TODO 목록 표시
- 필터/정렬 기능 지원
- 페이지네이션 지원

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-004-001 | TODO 리스트 조회 (전체) | 필수 |
| P0 | REQ-BE-004-002 | TODO 단건 상세 조회 | 필수 |
| P0 | REQ-BE-004-003 | 완료/미완료 필터 | 필수 |
| P0 | REQ-BE-004-004 | 사용자별 데이터 격리 | 필수 |
| P1 | REQ-BE-004-005 | 우선순위 필터 | 중요 |
| P1 | REQ-BE-004-006 | 카테고리별 필터 | 중요 |
| P1 | REQ-BE-004-007 | 마감일자 정렬 (오름/내림) | 중요 |
| P1 | REQ-BE-004-008 | 페이지네이션 (limit/offset) | 중요 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | JWT 인증 필수 |
| 보안 | 타 사용자 데이터 접근 차단 |
| 성능 | 조회 응답 300ms 이내 |
| 성능 | 1000개 이상 시 페이지네이션 필수 |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-004-01: TODO 리스트 조회
| 항목 | 내용 |
|------|------|
| API ID | API-BE-004-01 |
| Method | GET |
| Endpoint | /api/todos |
| 설명 | 사용자 TODO 목록 조회 |

#### Query Parameters
| 파라미터 | 타입 | 필수 | 설명 | 기본값 |
|----------|------|------|------|--------|
| isCompleted | boolean | No | 완료 여부 필터 | 전체 |
| priority | string | No | 우선순위 필터 (LOW/MEDIUM/HIGH) | 전체 |
| categoryId | string | No | 카테고리 ID 필터 | 전체 |
| sortBy | string | No | 정렬 기준 (dueDate/priority/createdAt) | createdAt |
| sortOrder | string | No | 정렬 순서 (asc/desc) | desc |
| page | number | No | 페이지 번호 | 1 |
| limit | number | No | 페이지당 개수 | 20 |

#### Request Example
```
GET /api/todos?isCompleted=false&priority=HIGH&sortBy=dueDate&sortOrder=asc&page=1&limit=10
```

#### Response (성공 - 200 OK)
```json
{
  "success": true,
  "data": {
    "todos": [
      {
        "id": "todo-uuid-1",
        "title": "프로젝트 문서 작성",
        "description": "Argus 프로젝트 PRD 초안 작성하기",
        "isCompleted": false,
        "priority": "HIGH",
        "dueDate": "2026-07-05",
        "category": {
          "id": "category-uuid",
          "name": "업무"
        },
        "createdAt": "2026-06-30T10:00:00Z",
        "updatedAt": "2026-06-30T10:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "limit": 10,
      "total": 45,
      "totalPages": 5
    }
  }
}
```

#### API-004-02: TODO 상세 조회
| 항목 | 내용 |
|------|------|
| API ID | API-BE-004-02 |
| Method | GET |
| Endpoint | /api/todos/:id |
| 설명 | 단일 TODO 상세 조회 |

#### Response (성공 - 200 OK)
```json
{
  "success": true,
  "data": {
    "todo": {
      "id": "todo-uuid",
      "title": "프로젝트 문서 작성",
      "description": "Argus 프로젝트 PRD 초안 작성하기",
      "isCompleted": false,
      "priority": "HIGH",
      "dueDate": "2026-07-05",
      "category": {
        "id": "category-uuid",
        "name": "업무"
      },
      "completedAt": null,
      "createdAt": "2026-06-30T10:00:00Z",
      "updatedAt": "2026-06-30T10:00:00Z"
    }
  }
}
```

#### 에러 코드
| HTTP Code | ErrorCode | 설명 |
|-----------|-----------|------|
| 400 | INVALID_QUERY | 잘못된 쿼리 파라미터 |
| 401 | UNAUTHORIZED | 인증되지 않음 |
| 403 | FORBIDDEN | 타 사용자 TODO 접근 |
| 404 | TODO_NOT_FOUND | TODO를 찾을 수 없음 |
| 500 | INTERNAL_ERROR | 서버 내부 에러 |

### 3.2 로그 플랜
| 이벤트 | 로그 레벨 | 내용 |
|--------|-----------|------|
| 리스트 조회 | INFO | 사용자 ID, 필터 조건 |
| 상세 조회 | INFO | 사용자 ID, TODO ID |
| 타 사용자 접근 시도 | WARN | 사용자 ID, TODO ID |

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[DBA] -->|todos 인덱스| B[BACKEND]
    C[FRONTEND] -->|조회 요청| B[BACKEND]
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-BE-004-001 | BACKEND | DBA | 인덱스 활용 조회 확인 | 완료 |
| TASK-BE-004-002 | FRONTEND | BACKEND | 페이지네이션 협의 | 대기 |

---

## 5. 구현 가이드

### 5.1 핵심 로직 (todo.service.ts)
```typescript
import { prisma } from '../lib/prisma';

export class TodoService {
  // 리스트 조회
  async findAll(userId: string, query: TodoQueryDto) {
    const where = {
      userId,
      deletedAt: null,
      ...(query.isCompleted !== undefined && { isCompleted: query.isCompleted }),
      ...(query.priority && { priority: query.priority }),
      ...(query.categoryId && { categoryId: query.categoryId })
    };

    const [todos, total] = await Promise.all([
      prisma.todo.findMany({
        where,
        include: { category: true },
        orderBy: this.getOrderBy(query.sortBy, query.sortOrder),
        skip: ((query.page || 1) - 1) * (query.limit || 20),
        take: query.limit || 20
      }),
      prisma.todo.count({ where })
    ]);

    return {
      todos,
      pagination: {
        page: query.page || 1,
        limit: query.limit || 20,
        total,
        totalPages: Math.ceil(total / (query.limit || 20))
      }
    };
  }

  // 상세 조회
  async findById(userId: string, todoId: string) {
    const todo = await prisma.todo.findFirst({
      where: {
        id: todoId,
        deletedAt: null
      },
      include: { category: true }
    });

    if (!todo) {
      throw new NotFoundError('TODO_NOT_FOUND');
    }

    // 사용자 권한 확인
    if (todo.userId !== userId) {
      throw new ForbiddenError('FORBIDDEN');
    }

    return { todo };
  }

  private getOrderBy(sortBy?: string, sortOrder: 'asc' | 'desc' = 'desc') {
    const order = sortOrder === 'asc' ? 'asc' : 'desc';
    switch (sortBy) {
      case 'dueDate':
        return { dueDate: order };
      case 'priority':
        return { priority: order };
      default:
        return { createdAt: 'desc' as const };
    }
  }
}
```

### 5.2 Controller (todo.controller.ts)
```typescript
export class TodoController {
  async findAll(req: Request, res: Response) {
    const result = await todoService.findAll(req.userId, req.query);
    res.json({
      success: true,
      data: result
    });
  }

  async findById(req: Request, res: Response) {
    const result = await todoService.findById(req.userId, req.params.id);
    res.json({
      success: true,
      data: result
    });
  }
}
```

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-004-01 | 전체 TODO 조회 | 사용자의 모든 TODO 반환 |
| TC-BE-004-02 | 미완료 필터 조회 | isCompleted=false 항목만 |
| TC-BE-004-03 | 우선순위 필터 | 해당 우선순위 항목만 |
| TC-BE-004-04 | 마감일자 정렬 | dueDate 순서대로 정렬 |
| TC-BE-004-05 | 페이지네이션 | 지정된 개수만큼 반환 |
| TC-BE-004-06 | 상세 조회 | 단일 TODO 반환 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-004-E01 | 인증 없이 요청 | 401, UNAUTHORIZED |
| TC-BE-004-E02 | 존재하지 않는 TODO | 404, TODO_NOT_FOUND |
| TC-BE-004-E03 | 타 사용자 TODO 접근 | 403, FORBIDDEN |
| TC-BE-004-E04 | 잘못된 쿼리 파라미터 | 400, INVALID_QUERY |

---

## 7. 검수 기준
- [ ] 리스트 조회 API 정상 동작
- [ ] 상세 조회 API 정상 동작
- [ ] 필터 기능 (완료, 우선순위, 카테고리)
- [ ] 정렬 기능 (마감일자, 우선순위)
- [ ] 페이지네이션 동작
- [ ] 사용자 권한 확인 동작
- [ ] 테스트 케이스 통과

---

## 8. 참고 자료
