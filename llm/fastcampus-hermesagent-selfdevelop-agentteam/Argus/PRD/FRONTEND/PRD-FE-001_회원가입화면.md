# [PRD-FE-001] 회원가입 화면

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | FRONTEND |
| 기능 ID | PRD-FE-001 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-FE-001
- **기능명**: 회원가입 화면
- **담당 에이전트**: FRONTEND

### 1.2 기능 설명
사용자가 Argus 서비스에 가입하기 위한 회원가입 폼 화면을 제공합니다.

### 1.3 기능 목적
- 직관적인 회원가입 경로 제공
- 실시간 입력 유효성 검사
- 명활한 에러 메시지 표시

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-FE-001-001 | 이메일 입력 필드 제공 | 필수 |
| P0 | REQ-FE-001-002 | 비밀번호 입력 필드 제공 (표시/숨김 토글) | 필수 |
| P0 | REQ-FE-001-003 | 비밀번호 확인 필드 제공 | 필수 |
| P0 | REQ-FE-001-004 | 실시간 이메일 형식 검사 | 필수 |
| P0 | REQ-FE-001-005 | 실시간 비밀번호 일치 검사 | 필수 |
| P1 | REQ-FE-001-006 | 닉네임 입력 필드 (선택) | 중요 |
| P1 | REQ-FE-001-007 | 이용약관 동의 체크박스 | 중요 |
| P1 | REQ-FE-001-008 | 로그인 화면 이동 링크 | 중요 |
| P2 | REQ-FE-001-009 | 소셜 로그인 버튼 (나중에) | 선택 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| UI/UX | 반응형 디자인 (Mobile 지원) |
| UX | 입력 중 실시간 피드백 |
| UX | 로딩 상태 표시 |
| UX | 키보드 접근성 (Enter 제출) |

---

## 3. 상세 설계

### 3.1 UI/UX 설계

#### 화면 ID: UI-FE-001-01 (회원가입 화면)

| 영역 | 컴포넌트 | 설명 |
|------|----------|------|
| 헤더 | 로고 + 타이틀 | "Argus" 로고, "회원가입" 제목 |
| 폼 영역 | 이메일 입력 | placeholder: "이메일 주소" |
| 폼 영역 | 이메일 에러 메시지 | 유효하지 않은 경우 표시 |
| 폼 영역 | 비밀번호 입력 | placeholder: "비밀번호 (8자 이상)" |
| 폼 영역 | 비밀번호 토글 | 눈 아이콘으로 표시/숨김 |
| 폼 영역 | 비밀번호 강도 표시 | 약함/중간/강함 색상 표시 |
| 폼 영역 | 비밀번호 확인 | placeholder: "비밀번호 확인" |
| 폼 영역 | 비밀번호 일치 메시지 | "비밀번호가 일치합니다" / "불일치" |
| 폼 영역 | 닉네임 입력 | placeholder: "닉네임 (선택)" |
| 폼 영역 | 이용약관 동의 | 체크박스 + 링크 |
| 폼 영역 | 가입 버튼 | "가입하기" 버튼 |
| 푸터 | 로그인 링크 | "이미 계정이 있으신가요? 로그인" |

#### 레이아웃 구조
```
┌─────────────────────────────────────┐
│           [로고]  회원가입            │
├─────────────────────────────────────┤
│                                     │
│  ┌───────────────────────────────┐ │
│  │ 이메일 주소                    │ │
│  │ [______________]              │ │
│  │ 올바른 이메일 형식이 아닙니다  │ │ ← 에러 메시지 (적색)
│  └───────────────────────────────┘ │
│                                     │
│  ┌───────────────────────────────┐ │
│  │ 비밀번호            [👁️]      │ │
│  │ [______________]              │ │
│  │ ▓▓▓▓▓▓▓▓ 8자 이상 입력하세요  │ │ ← 강도 표시
│  └───────────────────────────────┘ │
│                                     │
│  ┌───────────────────────────────┐ │
│  │ 비밀번호 확인    [👁️]         │ │
│  │ [______________]              │ │
│  │ ✓ 비밀번호가 일치합니다       │ │ ← 성공 메시지 (녹색)
│  └───────────────────────────────┘ │
│                                     │
│  ┌───────────────────────────────┐ │
│  │ 닉네임 (선택)                 │ │
│  │ [______________]              │ │
│  └───────────────────────────────┘ │
│                                     │
│  ☐ 이용약관에 동의합니다            │
│                                     │
│  ┌───────────────────────────────┐ │
│  │       [ 가입하기 ]             │ │ ← 로딩 중 스피너
│  └───────────────────────────────┘ │
│                                     │
│  이미 계정이 있으신가요? [로그인]    │
└─────────────────────────────────────┘
```

### 3.2 상태 관리

| 상태 | 타입 | 초기값 | 설명 |
|------|------|--------|------|
| email | string | "" | 이메일 입력값 |
| emailError | string \| null | null | 이메일 에러 메시지 |
| password | string | "" | 비밀번호 입력값 |
| showPassword | boolean | false | 비밀번호 표시 여부 |
| passwordStrength | "weak" \| "medium" \| "strong" \| null | null | 비밀번호 강도 |
| confirmPassword | string | "" | 비밀번호 확인 입력값 |
| showConfirmPassword | boolean | false | 확인 비밀번호 표시 여부 |
| passwordMatch | boolean \| null | null | 비밀번호 일치 여부 |
| username | string | "" | 닉네임 입력값 |
| agreedToTerms | boolean | false | 이용약관 동의 여부 |
| isLoading | boolean | false | 가입 요청 중 |
| submitError | string \| null | null | 제출 에러 메시지 |

### 3.3 유효성 검사 규칙

| 필드 | 규칙 | 에러 메시지 |
|------|------|-------------|
| 이메일 | 정규식: `^[^\s@]+@[^\s@]+\.[^\s@]+$` | "올바른 이메일 형식이 아닙니다" |
| 비밀번호 | 8자 이상 | "비밀번호는 8자 이상이어야 합니다" |
| 비밀번호 | 영문+숫자 포함 | "영문과 숫자를 조합해주세요" |
| 비밀번호 확인 | password와 일치 | "비밀번호가 일치하지 않습니다" |
| 이용약관 | 체크 필수 | "이용약관에 동의해주세요" |

### 3.4 API 연동

#### POST /api/auth/register
```typescript
interface RegisterRequest {
  email: string;
  password: string;
  username?: string;
}

interface RegisterResponse {
  success: boolean;
  message: string;
  data: {
    user: {
      id: string;
      email: string;
      username: string | null;
    }
  };
}
```

---

## 4. 에이전트 간 협업

### 4.1 의존 관계
```mermaid
graph LR
    A[FRONTEND] -->|API 호출| B[BACKEND]
```

### 4.2 협업 태스크
| 태스크 ID | 의뢰 에이전트 | 수행 에이전트 | 내용 | 상태 |
|-----------|---------------|---------------|------|------|
| TASK-FE-001-001 | FRONTEND | BACKEND | API 스펙 확인 | 완료 |
| TASK-FE-001-002 | FRONTEND | BACKEND | 에러 코드 협의 | 대기 |

---

## 5. 구현 가이드

### 5.1 기술 스택
- React + TypeScript
- TailwindCSS
- React Hook Form
- Zod (스키마 검증)
- Axios

### 5.2 파일 구조
```
src/
├── pages/
│   └── Register.tsx
├── components/
│   └── auth/
│       ├── RegisterForm.tsx
│       ├── PasswordInput.tsx
│       └── PasswordStrength.tsx
├── hooks/
│   └── useRegister.ts
├── services/
│   └── auth.service.ts
└── schemas/
    └── register.schema.ts
```

### 5.3 Zod 스키마 (register.schema.ts)
```typescript
import { z } from 'zod';

export const registerSchema = z.object({
  email: z.string()
    .min(1, '이메일을 입력해주세요')
    .email('올바른 이메일 형식이 아닙니다'),
  password: z.string()
    .min(8, '비밀번호는 8자 이상이어야 합니다')
    .regex(/[A-Za-z]/, '영문을 포함해주세요')
    .regex(/[0-9]/, '숫자를 포함해주세요'),
  confirmPassword: z.string(),
  username: z.string().optional(),
  agreedToTerms: z.boolean().refine(val => val === true, {
    message: '이용약관에 동의해주세요'
  })
}).refine(data => data.password === data.confirmPassword, {
  message: '비밀번호가 일치하지 않습니다',
  path: ['confirmPassword']
});
```

### 5.4 컴포넌트 구조 (RegisterForm.tsx)
```typescript
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { registerSchema } from '@/schemas/register.schema';

export function RegisterForm() {
  const { register, handleSubmit, watch, formState } = useForm({
    resolver: zodResolver(registerSchema)
  });

  const password = watch('password');
  const confirmPassword = watch('confirmPassword');

  const onSubmit = async (data) => {
    // API 호출
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      {/* 이메일 */}
      <input {...register('email')} placeholder="이메일 주소" />
      {formState.errors.email && (
        <span className="error">{formState.errors.email.message}</span>
      )}

      {/* 비밀번호 */}
      <PasswordInput
        {...register('password')}
        showStrength={true}
      />

      {/* 비밀번호 확인 */}
      <PasswordInput
        {...register('confirmPassword')}
        showMatch={true}
        matchWith={password}
      />

      {/* 닉네임 */}
      <input {...register('username')} placeholder="닉네임 (선택)" />

      {/* 이용약관 */}
      <label>
        <input type="checkbox" {...register('agreedToTerms')} />
        이용약관에 동의합니다
      </label>

      {/* 제출 버튼 */}
      <button type="submit" disabled={formState.isSubmitting}>
        {formState.isSubmitting ? '가입 중...' : '가입하기'}
      </button>
    </form>
  );
}
```

---

## 6. 테스트 시나리오

### 6.1 정상 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-FE-001-01 | 정상 회원가입 | 성공 메시지 + 로그인 화면 이동 |
| TC-FE-001-02 | 실시간 이메일 검사 | 입력 중 즉시 피드백 |
| TC-FE-001-03 | 비밀번호 토글 | 눈 아이콘 클릭 시 표시/숨김 |
| TC-FE-001-04 | 비밀번호 강도 표시 | 입력에 따라 색상 변경 |

### 6.2 예외 케이스
| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-FE-001-E01 | 중복 이메일 | 서버 에러 메시지 표시 |
| TC-FE-001-E02 | 비밀번호 불일치 | "일치하지 않습니다" 메시지 |
| TC-FE-001-E03 | 약관 미동의 제출 | "동의해주세요" 메시지 |
| TC-FE-001-E04 | 네트워크 에러 | "네트워크 오류" 메시지 + 재시도 버튼 |

---

## 7. 검수 기준
- [ ] 회원가입 화면 UI 구현 완료
- [ ] 이메일/비밀번호 입력 필드 동작
- [ ] 실시간 유효성 검사 동작
- [ ] 비밀번호 표시/숨김 토글 기능
- [ ] 비밀번호 강도 표시 기능
- [ ] API 연동 및 에러 처리
- [ ] 반응형 디자인 (Mobile 지원)
- [ ] 테스트 케이스 통과

---

## 8. 참고 자료
- React Hook Form: https://react-hook-form.com/
- Zod: https://zod.dev/
