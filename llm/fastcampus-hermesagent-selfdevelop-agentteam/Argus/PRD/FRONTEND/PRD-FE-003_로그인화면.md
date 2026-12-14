# [PRD-FE-003] 로그인 화면

## 📋 문서 정보
| 항목 | 내용 |
|------|------|
| 문서 버전 | v1.0 |
| 작성일자 | 2026-06-30 |
| 담당 에이전트 | FRONTEND |
| 기능 ID | PRD-FE-003 |

---

## 1. 기능 개요
### 1.1 기능명
- **기능 ID**: PRD-FE-003
- **기능명**: 로그인 화면
- **담당 에이전트**: FRONTEND

### 1.2 기능 설명
사용자가 이메일과 비밀번호로 로그인하는 화면을 제공합니다.

### 1.3 기능 목적
- 사용자 인증
- 토큰 저장 및 관리

---

## 2. 요구사항

### 2.1 기능 요구사항
| 우선순위 | 요구사항 ID | 요구사항 내용 | 비고 |
|----------|-------------|---------------|------|
| P0 | REQ-FE-003-001 | 이메일 입력 필드 | 필수 |
| P0 | REQ-FE-003-002 | 비밀번호 입력 필드 (표시/숨김) | 필수 |
| P0 | REQ-FE-003-003 | 로그인 버튼 | 필수 |
| P0 | REQ-FE-003-004 | Access Token 저장 | 필수 |
| P0 | REQ-FE-003-005 | Refresh Token 쿠키 저장 | 필수 |
| P1 | REQ-FE-003-006 | 자동 로그인 (Remember Me) | 중요 |
| P1 | REQ-FE-003-007 | 회원가입 링크 | 중요 |
| P1 | REQ-FE-003-008 | 비밀번호 찾기 링크 | 중요 |

### 2.2 비기능 요구사항
| 구분 | 요구사항 |
|------|----------|
| UX | 로딩 중 버튼 비활성화 |
| UX | 에러 메시지 표시 |
| 보안 | 비밀번호 입력 자동완성 지원 |

---

## 3. 상세 설계

### 3.1 UI/UX 설계

#### 화면 ID: UI-FE-003-01 (로그인 화면)

| 영역 | 컴포넌트 | 설명 |
|------|----------|------|
| 헤더 | 로고 + 타이틀 | "Argus" 로고, "로그인" |
| 폼 영역 | 이메일 입력 | placeholder: "이메일 주소" |
| 폼 영역 | 비밀번호 입력 | placeholder: "비밀번호", 토글 버튼 |
| 폼 영역 | Remember Me | 체크박스 |
| 폼 영역 | 로그인 버튼 | "로그인" |
| 링크 영역 | 회원가입/비밀번호 찾기 | 하단 링크 |

#### 레이아웃
```
┌─────────────────────────────────────┐
│           [로고]  로그인             │
├─────────────────────────────────────┤
│                                     │
│  ┌───────────────────────────────┐ │
│  │ 이메일 주소                    │ │
│  │ [______________]              │ │
│  └───────────────────────────────┘ │
│                                     │
│  ┌───────────────────────────────┐ │
│  │ 비밀번호            [👁️]      │ │
│  │ [______________]              │ │
│  └───────────────────────────────┘ │
│                                     │
│  ☐ 로그인 상태 유지                 │
│                                     │
│  ┌───────────────────────────────┐ │
│  │         [ 로그인 ]             │ │
│  └───────────────────────────────┘ │
│                                     │
│  회원가입  |  비밀번호 찾기          │
└─────────────────────────────────────┘
```

### 3.2 API 연동

#### POST /api/auth/login
```typescript
interface LoginRequest {
  email: string;
  password: string;
}

interface LoginResponse {
  success: boolean;
  data: {
    user: { id: string; email: string; username: string | null };
    tokens: { accessToken: string; expiresIn: number };
  };
}
```

### 3.3 토큰 저장 방식

| 토큰 | 저장 방식 | 만료 |
|------|-----------|------|
| Access Token | localStorage / Memory | 15분 |
| Refresh Token | HttpOnly Cookie | 7일 |

---

## 4. 구현 가이드

### 4.1 컴포넌트
```typescript
export function LoginForm() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const { login, isLoading } = useAuth();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await login({ email, password });
      // TODO 리스트 페이지로 이동
    } catch (error) {
      // 에러 메시지 표시
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      {/* 이메일 */}
      <input
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="이메일 주소"
        autoComplete="email"
        required
      />

      {/* 비밀번호 */}
      <div className="relative">
        <input
          type={showPassword ? 'text' : 'password'}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="비밀번호"
          autoComplete="current-password"
          required
        />
        <button type="button" onClick={() => setShowPassword(!s)}>
          {showPassword ? '🙈' : '👁️'}
        </button>
      </div>

      {/* Remember Me */}
      <label>
        <input
          type="checkbox"
          checked={rememberMe}
          onChange={(e) => setRememberMe(e.target.checked)}
        />
        로그인 상태 유지
      </label>

      {/* 제출 */}
      <button type="submit" disabled={isLoading}>
        {isLoading ? '로그인 중...' : '로그인'}
      </button>

      {/* 링크 */}
      <div className="flex gap-4">
        <Link to="/register">회원가입</Link>
        <Link to="/forgot-password">비밀번호 찾기</Link>
      </div>
    </form>
  );
}
```

---

## 5. 테스트 시나리오

| 번호 | 테스트 항목 | 예상 결과 |
|------|-------------|-----------|
| TC-FE-003-01 | 정상 로그인 | 토큰 저장 + 메인 화면 이동 |
| TC-FE-003-02 | 잘못된 비밀번호 | 에러 메시지 표시 |
| TC-FE-003-03 | 비밀번호 토글 | 표시/숨김 동작 |
| TC-FE-003-04 | Remember Me | 선택 시 로그인 유지 |

---

## 6. 검수 기준
- [ ] 로그인 화면 UI
- [ ] API 연동
- [ ] 토큰 저장 동작
- [ ] 에러 처리
