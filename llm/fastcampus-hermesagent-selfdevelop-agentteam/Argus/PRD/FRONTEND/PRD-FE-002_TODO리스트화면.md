# [PRD-FE-002] TODO 리스트 화면

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | FRONTEND |
| 기능 ID | PRD-FE-002 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-FE-002
- **기능명**: TODO 리스트 화면
- **담당 에이전트**: FRONTEND

### 1.2 기능 설명
사용자의 TODO 목록을 표시하고 관리하는 메인 화면입니다.

### 1.3 기능 목적
- TODO 목록 확인
- 필터/정렬 기능 제공
- 빠른 TODO 생성 및 완료 처리

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-FE-002-001 | TODO 카드 리스트 표시 | 필수 |
| P0 | REQ-FE-002-002 | 완료 체크박스 | 필수 |
| P0 | REQ-FE-002-003 | 우선순위 표시 (색상) | 필수 |
| P0 | REQ-FE-002-004 | 마감일자 표시 | 필수 |
| P0 | REQ-FE-002-005 | 새 TODO 생성 버튼 | 필수 |
| P1 | REQ-FE-002-006 | 완료/미완료 필터 | 중요 |
| P1 | REQ-FE-002-007 | 우선순위 필터 | 중요 |
| P1 | REQ-FE-002-008 | 마감일자 정렬 | 중요 |
| P1 | REQ-FE-002-009 | 페이지네이션 | 중요 |
| P2 | REQ-FE-002-010 | 드래그앤드롭 정렬 | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| UI/UX | 반응형 디자인 |
| UX | 로딩 스켈레톤 |
| UX | 빈 상태 메시지 |
| 성능 | 무한 스크롤 또는 페이지네이션 |

---

## 3. 상세 설계

### 3.1 UI/UX 설계

#### 화면 ID: UI-FE-002-01 (TODO 리스트)

| 영역 | 컴포넌트 | 설명 |
|------|----------|------|
| 헤더 | 제목 + 필터 버튼 | "내 TODO" + 필터 토글 |
| 필터 영역 | 완료/미완료 탭 | 탭 형태 |
| 필터 영역 | 우선순위 셀렉트 | 드롭다운 |
| 필터 영역 | 정렬 버튼 | 마감일/우선순위 |
| TODO 리스트 | TODO 카드 | 개별 항목 |
| TODO 카드 | 체크박스 | 완료 토글 |
| TODO 카드 | 제목 + 설명 | 클릭 시 상세 |
| TODO 카드 | 우선순위 배지 | HIGH(빨강)/MEDIUM(노랑)/LOW(파랑) |
| TODO 카드 | 마감일자 | D-3 형식 |
| TODO 카드 | 더보기 메뉴 | 수정/삭제 |
| FAB | + 버튼 | 새 TODO 모달 |

#### 레이아웃 구조
```
┌─────────────────────────────────────────┐
│  ☰  내 TODO        [완료] [미완료]      │
│  ┌─────────────────────────────────┐    │
│  │ 우선순위 ▼  정렬: 마감일 ▼      │    │
│  └─────────────────────────────────┘    │
│                                          │
│  ┌─────────────────────────────────┐    │
│  │ [ ] 프로젝트 문서 작성    [HIGH] │    │
│  │     Argus PRD 작성               │    │
│  │     📅 2026-07-05 (D-5)    [⋮]  │    │
│  └─────────────────────────────────┘    │
│                                          │
│  ┌─────────────────────────────────┐    │
│  │ [ ] 팀 미팅 준비          [MED] │    │
│  │     📅 2026-07-03 (D-3)    [⋮]  │    │
│  └─────────────────────────────────┘    │
│                                          │
│  ┌─────────────────────────────────┐    │
│  │ [✓] 이메일 정리           [LOW] │    │
│  │     완료됨                     [⋮]  │    │
│  └─────────────────────────────────┘    │
│                                          │
│                                 [+]      │ ← FAB
└─────────────────────────────────────────┘
```

### 3.2 상태 관리

| 상태 | 타입 | 초기값 | 설명 |
|------|------|--------|------|
| todos | Todo[] | [] | TODO 목록 |
| isLoading | boolean | true | 로딩 중 |
| filter | 'all' \| 'completed' \| 'active' | 'all' | 필터 |
| priorityFilter | string \| null | null | 우선순위 필터 |
| sortBy | 'dueDate' \| 'priority' \| 'createdAt' | 'dueDate' | 정렬 |
| sortOrder | 'asc' \| 'desc' | 'asc' | 정렬 순서 |
| page | number | 1 | 현재 페이지 |
| pagination | Pagination | | 페이지 정보 |

---

## 4. 에이전트 간 협업

### 4.1 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-FE-002-001 | FRONTEND | BACKEND | 필터 쿼리 형식 협의 | 완료 |

---

## 5. 구현 가이드

### 5.1 기술 스택
- React + TypeScript
- TailwindCSS
- React Query (데이터 패칭)
- Axios

### 5.2 컴포넌트 구조
```
src/
├── pages/
│   └── TodoList.tsx
├── components/
│   └── todo/
│       ├── TodoCard.tsx
│       ├── TodoFilter.tsx
│       ├── TodoList.tsx
│       └── CreateTodoModal.tsx
└── hooks/
    └── useTodos.ts
```

### 5.3 TodoCard 컴포넌트
```typescript
interface TodoCardProps {
  todo: Todo;
  onToggle: (id: string) => void;
  onClick: (todo: Todo) => void;
}

export function TodoCard({ todo, onToggle, onClick }: TodoCardProps) {
  const priorityColors = {
    HIGH: 'bg-red-100 text-red-700',
    MEDIUM: 'bg-yellow-100 text-yellow-700',
    LOW: 'bg-blue-100 text-blue-700'
  };

  const daysUntilDue = differenceInDays(
    new Date(todo.dueDate),
    new Date()
  );

  return (
    <div className={`
      bg-white rounded-lg p-4 shadow-sm
      ${todo.isCompleted ? 'opacity-60' : ''}
    `}>
      <div className="flex items-start gap-3">
        {/* 체크박스 */}
        <input
          type="checkbox"
          checked={todo.isCompleted}
          onChange={() => onToggle(todo.id)}
          className="mt-1"
        />

        {/* 내용 */}
        <div className="flex-1 cursor-pointer" onClick={() => onClick(todo)}>
          <h3 className={`font-medium ${todo.isCompleted ? 'line-through' : ''}`}>
            {todo.title}
          </h3>
          {todo.description && (
            <p className="text-sm text-gray-500 mt-1">{todo.description}</p>
          )}
        </div>

        {/* 우선순위 배지 */}
        <span className={`px-2 py-1 rounded text-xs ${priorityColors[todo.priority]}`}>
          {todo.priority}
        </span>

        {/* 더보기 */}
        <button className="p-1">⋮</button>
      </div>

      {/* 마감일자 */}
      {todo.dueDate && (
        <div className="mt-3 text-sm text-gray-500">
          📅 {format(todo.dueDate, 'yyyy-MM-dd')} (D-{daysUntilDue})
        </div>
      )}
    </div>
  );
}
```

---

## 6. 테스트 시나리오

| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-FE-002-01 | 리스트 로딩 | TODO 카드들 표시 |
| TC-FE-002-02 | 완료 체크박스 | 완료 상태 변경, API 호출 |
| TC-FE-002-03 | 필터 변경 | 필터된 목록 표시 |
| TC-FE-002-04 | 정렬 변경 | 정렬된 목록 표시 |
| TC-FE-002-05 | 빈 상태 | "TODO가 없습니다" 메시지 |
| TC-FE-002-06 | 카드 클릭 | 상세 화면 이동 |

---

## 7. 검수 기준
- [ ] TODO 리스트 화면 UI
- [ ] 완료 체크박스 동작
- [ ] 필터 기능 동작
- [ ] 정렬 기능 동작
- [ ] 페이지네이션 동작
- [ ] 반응형 디자인
