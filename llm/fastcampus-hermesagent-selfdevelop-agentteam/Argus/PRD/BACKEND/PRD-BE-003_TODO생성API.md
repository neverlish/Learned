# [PRD-BE-003] TODO 생성 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-003 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-003
- **기능명**: TODO 생성 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
사용자가 새로운 TODO 항목을 생성할 수 있는 API를 제공합니다.

### 1.3 기능 목적
- 사용자의 할 일을 등록
- 우선순위와 마감일자 설정 지원
- 카테고리 분류 지원

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-003-001 | 제목으로 TODO 생성 | 필수 |
| P0 | REQ-BE-003-002 | 인증된 사용자만 생성 가능 | 필수 |
| P0 | REQ-BE-003-003 | 생성자(user_id) 자동 매핑 | 필수 |
| P0 | REQ-BE-003-004 | 우선순위 설정 (기본: MEDIUM) | 필수 |
| P1 | REQ-BE-003-005 | 상세 설명(description) 저장 | 중요 |
| P1 | REQ-BE-003-006 | 마감일자(due_date) 설정 | 중요 |
| P1 | REQ-BE-003-007 | 카테고리 연결 | 중요 |
| P2 | REQ-BE-003-008 | 제목 길이 제한 (200자) | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | JWT 인증 필수 |
| 보안 | 사용자별 데이터 격리 |
| 성능 | 응답 시간 200ms 이내 |
| 무결성 | 제목 필수 (Not Null) |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-003-01: TODO 생성
| 항목 | 내용 |
|------|------|
| API ID | API-BE-003-01 |
| Method | POST |
| Endpoint | /api/todos |
| 설명 | 새 TODO 항목 생성 |

#### Request Headers
```
Authorization: Bearer {access_token}
```

#### Request Body
```json
{
  "title": "프로젝트 문서 작성",
  "description": "Argus 프로젝트 PRD 초안 작성하기",
  "priority": "HIGH",
  "dueDate": "2026-07-05",
  "categoryId": "uuid-optional"
}
```

#### Response (성공 - 201 Created)
```json
{
  "success": true,
  "message": "TODO가 생성되었습니다.",
  "data": {
    "todo": {
      "id": "todo-uuid",
      "title": "프로젝트 문서 작성",
      "description": "Argus 프로젝트 PRD 초안 작성하기",
      "isCompleted": false,
      "priority": "HIGH",
      "dueDate": "2026-07-05",
      "categoryId": "uuid-optional",
      "category": {
        "id": "uuid",
        "name": "업무"
      },
      "completedAt": null,
      "createdAt": "2026-06-30T10:00:00Z",
      "updatedAt": "2026-06-30T10:00:00Z"
    }
  }
}
```

#### Response (실패)
```json
// 401 Unauthorized
{
  "success": false,
  "message": "인증이 필요합니다.",
  "errorCode": "UNAUTHORIZED"
}

// 400 Bad Request - 제목 누락
{
  "success": false,
  "message": "제목은 필수 항목입니다.",
  "errorCode": "TITLE_REQUIRED"
}

// 400 Bad Request - 잘못된 날짜
{
  "success": false,
  "message": "올바른 날짜 형식이 아닙니다.",
  "errorCode": "INVALID_DATE"
}
```

#### 에러 코드
| HTTP Code | ErrorCode | 설명 |
|-----------|-----------|------|
| 400 | TITLE_REQUIRED | 제목 필수 |
| 400 | TITLE_TOO_LONG | 제목 200자 초과 |
| 400 | INVALID_PRIORITY | 잘못된 우선순위 |
| 400 | INVALID_DATE | 잘못된 날짜 형식 |
| 400 | CATEGORY_NOT_FOUND | 존재하지 않는 카테고리 |
| 401 | UNAUTHORIZED | 인증되지 않음 |
| 500 | INTERNAL_ERROR | 서버 내부 에러 |

### 3.2 우선순위 ENUM
| 값 | 설명 |
|----|------|
| LOW | 낮음 |
| MEDIUM | 중간 (기본값) |
| HIGH | 높음 |

### 3.3 로그 플랜
| 이벤트 | 로그 레벨 | 내용 |
|--------|-----------|------|
| TODO 생성 요청 | INFO | 사용자 ID, 제목 |
| TODO 생성 성공 | INFO | TODO ID, 사용자 ID |
| TODO 생성 실패 | WARN | 사용자 ID, 실패 사유 |

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[DBA] -->|todos 테이블| B[BACKEND]
    C[FRONTEND] -->|생성 요청| B[BACKEND]
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-BE-003-001 | BACKEND | DBA | todos 테이블 사용 확인 | 완료 |
| TASK-BE-003-002 | FRONTEND | BACKEND | API 스펙 공유 | 완료 |

---

## 5. 구현 가이드

### 5.1 기술 스택
- Node.js + TypeScript
- Express.js
- Prisma ORM
- JWT 인증 미들웨어

### 5.2 핵심 로직 (todo.service.ts)
```typescript
import { prisma } from '../lib/prisma';

export class TodoService {
  async create(userId: string, data: CreateTodoDto) {
    // 1. 카테고리 존재 확인 (있는 경우)
    if (data.categoryId) {
      const category = await prisma.category.findFirst({
        where: {
          id: data.categoryId,
          userId // 본인의 카테고리만 확인
        }
      });
      if (!category) {
        throw new NotFoundError('CATEGORY_NOT_FOUND');
      }
    }

    // 2. TODO 생성
    const todo = await prisma.todo.create({
      data: {
        userId,
        title: data.title,
        description: data.description || null,
        priority: data.priority || 'MEDIUM',
        dueDate: data.dueDate ? new Date(data.dueDate) : null,
        categoryId: data.categoryId || null
      },
      include: {
        category: true
      }
    });

    return { todo };
  }
}
```

### 5.3 인증 미들웨어 (auth.middleware.ts)
```typescript
import { Request, Response, NextFunction } from 'express';
import jwt from 'jsonwebtoken';

export function authenticate(req: Request, res: Response, next: NextFunction) {
  const token = req.headers.authorization?.replace('Bearer ', '');

  if (!token) {
    return res.status(401).json({
      success: false,
      message: '인증이 필요합니다.',
      errorCode: 'UNAUTHORIZED'
    });
  }

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET!) as any;
    req.userId = decoded.sub;
    next();
  } catch {
    return res.status(401).json({
      success: false,
      message: '유효하지 않은 토큰입니다.',
      errorCode: 'INVALID_TOKEN'
    });
  }
}
```

### 5.4 Validator (todo.validator.ts)
```typescript
import { z } from 'zod';

export const createTodoSchema = z.object({
  title: z.string()
    .min(1, '제목은 필수입니다.')
    .max(200, '제목은 200자 이하여야 합니다.'),
  description: z.string().optional(),
  priority: z.enum(['LOW', 'MEDIUM', 'HIGH']).optional(),
  dueDate: z.string().datetime().optional(),
  categoryId: z.string().uuid().optional()
});
```

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-003-01 | 최소 필드로 생성 (제목만) | 201 Created, priority=MEDIUM |
| TC-BE-003-02 | 전체 필드로 생성 | 모든 필드 포함된 TODO 반환 |
| TC-BE-003-03 | 카테고리 연결 | category 정보 포함 |
| TC-BE-003-04 | 인증된 사용자 | user_id 자동 매핑 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-003-E01 | 인증 없이 요청 | 401, UNAUTHORIZED |
| TC-BE-003-E02 | 제목 없이 요청 | 400, TITLE_REQUIRED |
| TC-BE-003-E03 | 제목 200자 초과 | 400, TITLE_TOO_LONG |
| TC-BE-003-E04 | 잘못된 priority | 400, INVALID_PRIORITY |
| TC-BE-003-E05 | 타인 카테고리 ID | 400, CATEGORY_NOT_FOUND |

---

## 7. 검수 기준
- [ ] API 정상 동작 (POST /api/todos)
- [ ] JWT 인증 미들웨어 동작
- [ ] 사용자별 데이터 격리 확인
- [ ] 우선순위 기본값 (MEDIUM) 적용
- [ ] 카테고리 연결 동작
- [ ] 에러 코드 정상 반환
- [ ] 테스트 케이스 통과

---

## 8. 참고 자료
- REST API Best Practices: https://restfulapi.net/
