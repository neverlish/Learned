# Argus — 의존성 설치 가이드

> 버전은 명시하지 않는다. `npm install`이 최신 안정 버전을 알아서 가져온다.
> 각 명령어를 해당 폴더에서 복사·실행하면 된다.

---

## 📁 폴더 구조
```
argus/
├── backend/
│   └── prisma/    # SQLite 스키마 (schema.prisma)
├── frontend/      # React + TypeScript + Tailwind
└── ...
```

---

## 📦 Root (루트 — `argus/`)
```bash
npm init -y
npm install -D concurrently
```

---

## 📦 Backend (`backend/`)
```bash
mkdir backend && cd backend
npm init -y
```

**dependencies (실행용)**
```bash
npm install express cors dotenv bcrypt jsonwebtoken \
            cookie-parser express-rate-limit zod @prisma/client
```

**devDependencies (개발용)**
```bash
npm install -D typescript ts-node @types/node \
            @types/express @types/cors @types/bcrypt @types/jsonwebtoken \
            prisma
```

**Prisma 초기화**
```bash
npx prisma init --datasource-provider sqlite
```

---

## 📦 Frontend (`frontend/`)
```bash
cd .. && mkdir frontend && cd frontend
npm create vite@latest . -- --template react-ts
```

**dependencies (실행용)**
```bash
npm install @tanstack/react-query axios date-fns \
            react-router-dom react-hook-form @hookform/resolvers zod
```

**devDependencies (개발용)**
```bash
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

> `react`, `react-dom`, `vite`, `@vitejs/plugin-react`, `typescript`,
> `@types/react`, `@types/react-dom`은 Vite 템플릿이 자동 설치한다.

---

## ✅ 의존성 매핑 (PRD ↔ 패키지)

| PRD 요구사항 | 패키지 |
|--------------|--------|
| 비밀번호 해시 (PRD-BE-001/002) | `bcrypt` + `@types/bcrypt` |
| JWT 토큰 (PRD-BE-002) | `jsonwebtoken` + `@types/jsonwebtoken` |
| Refresh Token HttpOnly Cookie (PRD-BE-002) | `cookie-parser` |
| Rate Limiting 분당 5회 (PRD-BE-001) | `express-rate-limit` |
| 입력 검증 | `zod` |
| DB 접근 (SQLite) | `@prisma/client` + `prisma` |
| CORS | `cors` + `@types/cors` |
| 환경변수 | `dotenv` |
| 프론트 데이터 패칭 | `@tanstack/react-query` |
| HTTP 클라이언트 | `axios` |
| 폼 관리 | `react-hook-form` + `@hookform/resolvers` |
| 날짜 처리 (D-day 표시) | `date-fns` |
| 라우팅 | `react-router-dom` |
| 스타일 | `tailwindcss` |

---

## 📝 Prisma 스키마 (`backend/prisma/schema.prisma`)
```prisma
datasource db {
  provider = "sqlite"
  url      = "file:../dev.db"
}

generator client {
  provider = "prisma-client-js"
}
```
