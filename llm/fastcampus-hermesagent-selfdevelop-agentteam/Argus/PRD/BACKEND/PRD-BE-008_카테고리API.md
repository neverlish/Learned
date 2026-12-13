# [PRD-BE-008] 카테고리 API

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | BACKEND |
| 기능 ID | PRD-BE-008 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-BE-008
- **기능명**: 카테고리 API
- **담당 에이전트**: BACKEND

### 1.2 기능 설명
TODO를 분류하는 카테고리의 생성, 조회, 수정, 삭제를 처리하는 API를 제공합니다.

### 1.3 기능 목적
- 사용자별 카테고리 관리
- TODO와 카테고리 연동

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-BE-008-001 | 카테고리 생성 | 필수 |
| P0 | REQ-BE-008-002 | 카테고리 리스트 조회 | 필수 |
| P0 | REQ-BE-008-003 | 카테고리 수정 | 필수 |
| P0 | REQ-BE-008-004 | 카테고리 삭제 | 필수 |
| P0 | REQ-BE-008-005 | 사용자별 카테고리 격리 | 필수 |
| P1 | REQ-BE-008-006 | 사용자 내 이름 중복 방지 | 중요 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| 보안 | JWT 인증 필수 |
| 보안 | 사용자별 데이터 격리 |
| 무결성 | Soft Delete |

---

## 3. 상세 설계

### 3.1 API 설계

#### API-008-01: 카테고리 생성
| 항목 | 내용 |
|------|------|
| Method | POST |
| Endpoint | /api/categories |

#### Request
```json
{
  "name": "업무",
  "color": "#FF5733"
}
```

#### Response (201 Created)
```json
{
  "success": true,
  "message": "카테고리가 생성되었습니다.",
  "data": {
    "category": {
      "id": "category-uuid",
      "name": "업무",
      "color": "#FF5733"
    }
  }
}
```

#### API-008-02: 카테고리 리스트 조회
| 항목 | 내용 |
|------|------|
| Method | GET |
| Endpoint | /api/categories |

#### Response (200 OK)
```json
{
  "success": true,
  "data": {
    "categories": [
      {
        "id": "uuid-1",
        "name": "업무",
        "color": "#FF5733",
        "todoCount": 5
      },
      {
        "id": "uuid-2",
        "name": "개인",
        "color": "#33C4FF",
        "todoCount": 3
      }
    ]
  }
}
```

#### API-008-03: 카테고리 수정
| 항목 | 내용 |
|------|------|
| Method | PUT |
| Endpoint | /api/categories/:id |

#### Request
```json
{
  "name": "직무",
  "color": "#FF0000"
}
```

#### API-008-04: 카테고리 삭제
| 항목 | 내용 |
|------|------|
| Method | DELETE |
| Endpoint | /api/categories/:id |

#### 에러 코드
| HTTP Code | ErrorCode | 설명 |
|-----------|-----------|------|
| 400 | NAME_DUPLICATE | 이름 중복 |
| 400 | INVALID_COLOR | 잘못된 색상 코드 |
| 401 | UNAUTHORIZED | 인증되지 않음 |
| 403 | FORBIDDEN | 타 사용자 카테고리 |
| 404 | CATEGORY_NOT_FOUND | 카테고리 없음 |

---

## 4. 구현 가이드

### 4.1 핵심 로직
```typescript
export class CategoryService {
  async create(userId: string, data: CreateCategoryDto) {
    // 이름 중복 확인
    const existing = await prisma.category.findFirst({
      where: {
        userId,
        name: data.name,
        deletedAt: null
      }
    });
    if (existing) throw new ConflictError('NAME_DUPLICATE');

    // 색상 형식 검증
    if (data.color && !/^#[0-9A-Fa-f]{6}$/.test(data.color)) {
      throw new BadRequestError('INVALID_COLOR');
    }

    const category = await prisma.category.create({
      data: {
        userId,
        name: data.name,
        color: data.color || null
      }
    });

    return { category };
  }

  async findAll(userId: string) {
    const categories = await prisma.category.findMany({
      where: { userId, deletedAt: null },
      include: {
        _count: { select: { todos: true } }
      }
    });

    return {
      categories: categories.map(c => ({
        ...c,
        todoCount: c._count.todos
      }))
    };
  }

  async update(userId: string, categoryId: string, data: UpdateCategoryDto) {
    const category = await prisma.category.findFirst({
      where: { id: categoryId, deletedAt: null }
    });
    if (!category) throw new NotFoundError('CATEGORY_NOT_FOUND');
    if (category.userId !== userId) throw new ForbiddenError('FORBIDDEN');

    // 이름 중복 확인 (변경하는 경우)
    if (data.name && data.name !== category.name) {
      const existing = await prisma.category.findFirst({
        where: { userId, name: data.name, deletedAt: null }
      });
      if (existing) throw new ConflictError('NAME_DUPLICATE');
    }

    const updated = await prisma.category.update({
      where: { id: categoryId },
      data: {
        ...(data.name !== undefined && { name: data.name }),
        ...(data.color !== undefined && { color: data.color })
      }
    });

    return { category: updated };
  }

  async delete(userId: string, categoryId: string) {
    const category = await prisma.category.findFirst({
      where: { id: categoryId, deletedAt: null }
    });
    if (!category) throw new NotFoundError('CATEGORY_NOT_FOUND');
    if (category.userId !== userId) throw new ForbiddenError('FORBIDDEN');

    // Soft Delete
    await prisma.category.update({
      where: { id: categoryId },
      data: { deletedAt: new Date() }
    });

    // 연결된 TODO의 categoryId를 NULL로 설정
    await prisma.todo.updateMany({
      where: { categoryId },
      data: { categoryId: null }
    });
  }
}
```

---

## 5. 테스트 시나리오

| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-BE-008-01 | 카테고리 생성 | 생성 성공 |
| TC-BE-008-02 | 중복 이름 생성 | 400, NAME_DUPLICATE |
| TC-BE-008-03 | 리스트 조회 | 사용자 카테고리만 |
| TC-BE-008-04 | 타인 카테고리 접근 | 403, FORBIDDEN |
| TC-BE-008-05 | 삭제 시 연결 TODO | categoryId NULL |

---

## 6. 검수 기준
- [ ] CRUD API 동작
- [ ] 사용자별 격리
- [ ] 이름 중복 방지
- [ ] Soft Delete
- [ ] 삭제 시 연결 TODO 처리
