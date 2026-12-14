# [PRD-FE-004] TODO 생성 모달

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | FRONTEND |
| 기능 ID | PRD-FE-004 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-FE-004
- **기능명**: TODO 생성 모달
- **담당 에이전트**: FRONTEND

### 1.2 기능 설명
새 TODO를 생성하는 모달 창입니다.

### 1.3 기능 목적
- 빠른 TODO 생성
- 필수 옵션 설정

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-FE-004-001 | 제목 입력 필드 | 필수 |
| P0 | REQ-FE-004-002 | 우선순위 선택 (LOW/MEDIUM/HIGH) | 필수 |
| P0 | REQ-FE-004-003 | 마감일자 선택 | 필수 |
| P0 | REQ-FE-004-004 | 생성/취소 버튼 | 필수 |
| P1 | REQ-FE-004-005 | 상세 설명 입력 (textarea) | 중요 |
| P1 | REQ-FE-004-006 | 카테고리 선택 | 중요 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| UX | ESC 키 닫기 |
| UX | 바깥 클릭 시 닫기 |
| UX | 제출 후 모달 닫기 |
| UX | 에러 시 모달 유지 |

---

## 3. 상세 설계

### 3.1 UI/UX 설계

#### 화면 ID: UI-FE-004-01 (TODO 생성 모달)

| 영역 | 컴포넌트 | 설명 |
|------|----------|------|
| 헤더 | 제목 + 닫기 버튼 | "새 TODO 만들기" × |
| 폼 영역 | 제목 입력 | placeholder: "할 일을 입력하세요" |
| 폼 영역 | 설명 입력 | placeholder: "상세 내용 (선택)" |
| 폼 영역 | 우선순위 선택 | 라디오 버튼 또는 셀렉트 |
| 폼 영역 | 마감일자 | 날짜 선택기 |
| 폼 영역 | 카테고리 선택 | 셀렉트 (존재하는 경우) |
| 푸터 | 취소/생성 버튼 | |

#### 레이아웃
```
┌─────────────────────────────────────────┐
│  새 TODO 만들기                   [×]    │
├─────────────────────────────────────────┤
│                                         │
│  제목 *                                 │
│  ┌─────────────────────────────────┐   │
│  │ 할 일을 입력하세요             │   │
│  └─────────────────────────────────┘   │
│                                         │
│  상세 내용                              │
│  ┌─────────────────────────────────┐   │
│  │                                 │   │
│  │                                 │   │
│  └─────────────────────────────────┘   │
│                                         │
│  우선순위 *                              │
│  ○ 낮음  ● 중간  ○ 높음                │
│                                         │
│  마감일자                               │
│  ┌─────────────────────────────────┐   │
│  │ [📅] 날짜 선택                  │   │
│  └─────────────────────────────────┘   │
│                                         │
│  카테고리                               │
│  ┌─────────────────────────────────┐   │
│  │ 카테고리 선택 ▼                 │   │
│  └─────────────────────────────────┘   │
│                                         │
│           [취소]  [만들기]             │
└─────────────────────────────────────────┘
```

### 3.2 상태 관리

| 상태 | 타입 | 초기값 | 설명 |
|------|------|--------|------|
| isOpen | boolean | false | 모달 열림 상태 |
| title | string | "" | 제목 |
| description | string | "" | 상세 설명 |
| priority | "LOW" \| "MEDIUM" \| "HIGH" | "MEDIUM" | 우선순위 |
| dueDate | Date \| null | null | 마감일자 |
| categoryId | string \| null | null | 카테고리 |
| isSubmitting | boolean | false | 제출 중 |
| errors | Record<string, string> | {} | 에러 |

---

## 4. 구현 가이드

### 4.1 컴포넌트
```typescript
export function CreateTodoModal({ isOpen, onClose, onSuccess }: Props) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState<Priority>('MEDIUM');
  const [dueDate, setDueDate] = useState<Date | null>(null);
  const [categoryId, setCategoryId] = useState<string | null>(null);
  const { createTodo, isLoading } = useTodos();

  const handleSubmit = async () => {
    try {
      await createTodo({
        title,
        description,
        priority,
        dueDate: dueDate?.toISOString(),
        categoryId
      });
      onSuccess(); // 목록 갱신
      onClose();
      // 초기화
      setTitle('');
      setDescription('');
      setPriority('MEDIUM');
      setDueDate(null);
    } catch (error) {
      // 에러 처리
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center">
      <div className="bg-white rounded-lg p-6 w-full max-w-md">
        {/* 헤더 */}
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-bold">새 TODO 만들기</h2>
          <button onClick={onClose}>×</button>
        </div>

        {/* 폼 */}
        <div className="space-y-4">
          {/* 제목 */}
          <div>
            <label className="block font-medium">제목 *</label>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="할 일을 입력하세요"
              className="w-full border rounded p-2"
            />
          </div>

          {/* 설명 */}
          <div>
            <label className="block font-medium">상세 내용</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="상세 내용 (선택)"
              rows={3}
              className="w-full border rounded p-2"
            />
          </div>

          {/* 우선순위 */}
          <div>
            <label className="block font-medium">우선순위 *</label>
            <div className="flex gap-4">
              {['LOW', 'MEDIUM', 'HIGH'].map((p) => (
                <label key={p} className="flex items-center gap-2">
                  <input
                    type="radio"
                    name="priority"
                    value={p}
                    checked={priority === p}
                    onChange={(e) => setPriority(e.target.value as Priority)}
                  />
                  {p === 'LOW' ? '낮음' : p === 'MEDIUM' ? '중간' : '높음'}
                </label>
              ))}
            </div>
          </div>

          {/* 마감일자 */}
          <div>
            <label className="block font-medium">마감일자</label>
            <input
              type="date"
              value={dueDate ? format(dueDate, 'yyyy-MM-dd') : ''}
              onChange={(e) => setDueDate(e.target.value ? new Date(e.target.value) : null)}
              className="w-full border rounded p-2"
            />
          </div>
        </div>

        {/* 버튼 */}
        <div className="flex justify-end gap-2 mt-6">
          <button
            onClick={onClose}
            className="px-4 py-2 border rounded"
            disabled={isLoading}
          >
            취소
          </button>
          <button
            onClick={handleSubmit}
            className="px-4 py-2 bg-blue-500 text-white rounded"
            disabled={!title || isLoading}
          >
            {isLoading ? '만드는 중...' : '만들기'}
          </button>
        </div>
      </div>
    </div>
  );
}
```

---

## 5. 테스트 시나리오

| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-FE-004-01 | 제목만 입력 후 생성 | 기본 우선순위(MEDIUM)으로 생성 |
| TC-FE-004-02 | 모든 필드 입력 후 생성 | 모든 값 반영된 TODO 생성 |
| TC-FE-004-03 | 제목 없이 생성 | 버튼 비활성화 |
| TC-FE-004-04 | 취소 버튼 클릭 | 모달 닫기, 입력 초기화 안 됨 |
| TC-FE-004-05 | ESC 키 | 모달 닫기 |

---

## 6. 검수 기준
- [ ] 모달 UI 구현
- [ ] API 연동
- [ ] 입력 유효성 검사
- [ ] 닫기 동작 (ESC/바깥 클릭/취소)
- [ ] 생성 후 모달 닫기
