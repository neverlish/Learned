# [PRD-FE-005] TODO 상세 화면

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | FRONTEND |
| 기능 ID | PRD-FE-005 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-FE-005
- **기능명**: TODO 상세 화면
- **담당 에이전트**: FRONTEND

### 1.2 기능 설명
단일 TODO의 상세 정보를 표시하고 수정하는 화면입니다.

### 1.3 기능 목적
- TODO 상세 조회
- TODO 수정
- TODO 삭제

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-FE-005-001 | TODO 상세 정보 표시 | 필수 |
| P0 | REQ-FE-005-002 | 수정 기능 | 필수 |
| P0 | REQ-FE-005-003 | 삭제 기능 | 필수 |
| P0 | REQ-FE-005-004 | 뒤로가기 | 필수 |
| P1 | REQ-FE-005-005 | 완료 상태 토글 | 중요 |

---

## 3. 상세 설계

### 3.1 UI/UX 설계

#### 화면 ID: UI-FE-005-01 (TODO 상세)

| 영역 | 컴포넌트 | 설명 |
|------|----------|------|
| 헤더 | 뒤로가기 + 제토 | ← 뒤로가기, 수정/삭제 메뉴 |
| 완료 영역 | 완료 버튼 | 큰 체크박스 또는 버튼 |
| 내용 영역 | 제목 | 큰 폰트 |
| 내용 영역 | 설명 | 여러 줄 |
| 메타 정보 | 우선순위/마감일/카테고리 | 태그 형태 |
| 삭제 모달 | 확인/취소 | |

#### 레이아웃
```
┌─────────────────────────────────────────┐
│  ←                     [편집] [삭제]    │
├─────────────────────────────────────────┤
│                                         │
│  ┌─────────────────────────────────┐    │
│  │                                 │    │
│  │         [완료 체크박스]          │    │ ← 큼
│  │                                 │    │
│  └─────────────────────────────────┘    │
│                                         │
│  프로젝트 문서 작성                      │
│  Argus 프로젝트 PRD 작성 및 검토       │
│                                         │
│  ┌─────────────────────────────────┐    │
│  │ 🔴 HIGH  📅 2026-07-05  #업무  │    │
│  └─────────────────────────────────┘    │
│                                         │
│  생성일: 2026-06-30 10:00               │
└─────────────────────────────────────────┘
```

---

## 4. 구현 가이드

### 4.1 컴포넌트
```typescript
export function TodoDetail({ todoId }: { todoId: string }) {
  const { data: todo, isLoading } = useTodo(todoId);
  const { updateTodo, deleteTodo, toggleComplete } = useTodos();
  const [isEditing, setIsEditing] = useState(false);
  const navigate = useNavigate();

  if (isLoading) return <Skeleton />;
  if (!todo) return <NotFound />;

  const handleDelete = () => {
    if (confirm('정말 삭제하시겠습니까?')) {
      deleteTodo(todoId);
      navigate('/todos');
    }
  };

  return (
    <div>
      {/* 헤더 */}
      <header className="flex justify-between items-center">
        <button onClick={() => navigate(-1)}>←</button>
        <div className="flex gap-2">
          <button onClick={() => setIsEditing(true)}>편집</button>
          <button onClick={handleDelete}>삭제</button>
        </div>
      </header>

      {/* 완료 영역 */}
      <button
        onClick={() => toggleComplete(todo.id)}
        className={`
          w-16 h-16 rounded-full border-4 flex items-center justify-center
          ${todo.isCompleted ? 'bg-green-500 border-green-500' : 'border-gray-300'}
        `}
      >
        {todo.isCompleted && <span className="text-white text-2xl">✓</span>}
      </button>

      {/* 내용 */}
      <h1 className={todo.isCompleted ? 'line-through opacity-60' : ''}>
        {todo.title}
      </h1>
      <p className="text-gray-600">{todo.description}</p>

      {/* 메타 정보 */}
      <div className="flex gap-2 mt-4">
        <span className={`px-2 py-1 rounded ${getPriorityColor(todo.priority)}`}>
          {todo.priority}
        </span>
        {todo.dueDate && (
          <span>📅 {format(new Date(todo.dueDate), 'yyyy-MM-dd')}</span>
        )}
        {todo.category && (
          <span>#{todo.category.name}</span>
        )}
      </div>

      {/* 수정 모달 */}
      {isEditing && (
        <EditTodoModal
          todo={todo}
          onClose={() => setIsEditing(false)}
          onSuccess={() => {
            setIsEditing(false);
            // TODO 갱신
          }}
        />
      )}
    </div>
  );
}
```

---

## 5. 검수 기준
- [ ] 상세 화면 UI
- [ ] 수정 기능
- [ ] 삭제 기능
- [ ] 완료 토글
