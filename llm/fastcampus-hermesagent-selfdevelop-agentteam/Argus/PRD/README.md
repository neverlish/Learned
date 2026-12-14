# Argus PRD 문서 목록

Argus 프로젝트의 PRD(Product Requirements Document) 문서 목록입니다.

---

## 📁 폴더 구조

```
PRD/
├── README.md (이 파일)
├── PRD_템플릿.md
├── FRONTEND/
│   ├── PRD-FE-001_회원가입화면.md
│   ├── PRD-FE-002_TODO리스트화면.md
│   ├── PRD-FE-003_로그인화면.md
│   ├── PRD-FE-004_TODO생성모달.md
│   └── PRD-FE-005_TODO상세화면.md
├── BACKEND/
│   ├── PRD-BE-001_회원가입API.md
│   ├── PRD-BE-002_로그인API.md
│   ├── PRD-BE-003_TODO생성API.md
│   ├── PRD-BE-004_TODO조회API.md
│   ├── PRD-BE-005_TODO수정API.md
│   ├── PRD-BE-006_TODO삭제API.md
│   ├── PRD-BE-007_TODO완료처리API.md
│   └── PRD-BE-008_카테고리API.md
└── DBA/
    ├── PRD-DBA-001_회원테이블설계.md
    ├── PRD-DBA-002_TODO테이블설계.md
    └── PRD-DBA-003_카테고리테이블설계.md
```

---

## 📋 PRD 목록

### FRONTEND (5개)

| ID | 문서명 | 상태 |
|----|--------|------|
| PRD-FE-001 | 회원가입 화면 | 작성 완료 |
| PRD-FE-002 | TODO 리스트 화면 | 작성 완료 |
| PRD-FE-003 | 로그인 화면 | 작성 완료 |
| PRD-FE-004 | TODO 생성 모달 | 작성 완료 |
| PRD-FE-005 | TODO 상세 화면 | 작성 완료 |

### BACKEND (8개)

| ID | 문서명 | 상태 |
|----|--------|------|
| PRD-BE-001 | 회원가입 API | 작성 완료 |
| PRD-BE-002 | 로그인 API | 작성 완료 |
| PRD-BE-003 | TODO 생성 API | 작성 완료 |
| PRD-BE-004 | TODO 조회 API | 작성 완료 |
| PRD-BE-005 | TODO 수정 API | 작성 완료 |
| PRD-BE-006 | TODO 삭제 API | 작성 완료 |
| PRD-BE-007 | TODO 완료 처리 API | 작성 완료 |
| PRD-BE-008 | 카테고리 API | 작성 완료 |

### DBA (3개)

| ID | 문서명 | 상태 |
|----|--------|------|
| PRD-DBA-001 | 회원 테이블 설계 | 작성 완료 |
| PRD-DBA-002 | TODO 테이블 설계 | 작성 완료 |
| PRD-DBA-003 | 카테고리 테이블 설계 | 작성 완료 |

---

## 🔄 개발 순서 (권장)

### Phase 1: 기본 설정
1. **DBA**: 회원 테이블 설계 (PRD-DBA-001)
2. **DBA**: 카테고리 테이블 설계 (PRD-DBA-003)
3. **DBA**: TODO 테이블 설계 (PRD-DBA-002)

### Phase 2: 인증 기능
4. **BACKEND**: 회원가입 API (PRD-BE-001)
5. **FRONTEND**: 회원가입 화면 (PRD-FE-001)
6. **BACKEND**: 로그인 API (PRD-BE-002)
7. **FRONTEND**: 로그인 화면 (PRD-FE-003)

### Phase 3: TODO CRUD
8. **BACKEND**: TODO 생성 API (PRD-BE-003)
9. **FRONTEND**: TODO 생성 모달 (PRD-FE-004)
10. **BACKEND**: TODO 조회 API (PRD-BE-004)
11. **FRONTEND**: TODO 리스트 화면 (PRD-FE-002)
12. **BACKEND**: TODO 수정 API (PRD-BE-005)
13. **BACKEND**: TODO 삭제 API (PRD-BE-006)
14. **BACKEND**: TODO 완료 처리 API (PRD-BE-007)
15. **FRONTEND**: TODO 상세 화면 (PRD-FE-005)

### Phase 4: 카테고리
16. **BACKEND**: 카테고리 API (PRD-BE-008)

---

## 📝 PRD 템플릿

모든 PRD는 `PRD_템플릿.md`를 기반으로 작성되었습니다.

---

## 🔄 에이전트 간 협업 흐름

```mermaid
graph LR
    A[DBA] -->|테이블 설계| B[BACKEND]
    B -->|API 요청사항| A
    B -->|API 응답| C[FRONTEND]
    C -->|UI 요구사항| B
```

### 협업 규칙
1. **DBA → BACKEND**: 테이블 스키마 확정 후 마이그레이션 전달
2. **BACKEND → FRONTEND**: API 스펙(Endpoint, Request/Response) 공유
3. **FRONTEND → BACKEND**: 에러 코드, UI 요구사항 전달

---

## 📌 기능별 의존关系

| 기능 | 선행 작업 |
|------|-----------|
| 회원가입/로그인 | 회원 테이블 설계 |
| TODO CRUD | TODO 테이블 설계, 인증 완료 |
| 카테고리 | 카테고리 테이블 설계, 인증 완료 |
| TODO-카테고리 연동 | 카테고리 API 완료 |

---

## ✅ 검수 체크리스트

각 PRD 문서 하단의 검수 기준을 참고하여 개발 완료 후 확인하세요.

---

## 📞 문서 관리

- **작성일**: 2026-06-30
- **버전**: v1.0
- **관리자**: Argus 팀

변경사항이 있을 경우 각 PRD 문서의 수정이력을 업데이트하세요.
