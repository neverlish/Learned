# Lab 04 — Codex가 먼저 읽어야 할 기준 만들기

## 0. 이 랩이 끝나면

- repo 작업 기준을 root `AGENTS.md`에 고정합니다.
- `Project Overview`, `Before Editing`, `Commands`, `Rules`, `Before Final Response` 다섯 섹션을 만듭니다.
- 새 Codex 세션이 기준을 읽는지 확인합니다.
- 예상 소요 시간은 45분입니다.

## 1. 시작 전 상태 확인

- root `AGENTS.md`는 아직 없어야 합니다.
- Lab 02 notes와 Lab 03 작업 경계 기록을 읽을 수 있어야 합니다.
- 위치 규칙은 `labs/CONVENTIONS.md`를 기준으로 사용합니다.

## 2. 실습 목표와 산출물

| 단계 | 핵심 작업 | 결과 |
| --- | --- | --- |
| E1 | 프로젝트의 확인된 목적과 기술 구성을 기록합니다. | root `AGENTS.md`의 `Project Overview` |
| E2 | 이전 실패 기록과 repo 근거를 병렬 조사하고, 지속 기준과 실행 명령을 연결합니다. | 공용 근거표, `Before Editing`, `Commands` |
| E3 | 공용 근거를 금지 규칙으로 바꾸고 가상 상황에 적용합니다. | 반례 검증을 통과한 `Rules` |
| E4 | 완료 전 검증과 응답 기준을 추가하고 새 Task에서 실제 적용 여부를 확인합니다. | `Before Final Response`와 완료 커밋 |

## 3. 실습

### E1. Project Overview 작성하기

#### 설계 질문

- 이 repo의 목적과 기술 스택을 몇 문장으로 설명할 수 있나요?
- 아직 결정되지 않은 정책을 overview에 섞고 있지 않나요?

#### 실행

root `AGENTS.md`를 만들고 현재 파일로 확인 가능한 프로젝트 목적, 런타임, 저장 방식을 `## Project Overview`에 적습니다.

```
목표: root AGENTS.md를 생성하고 ## Project Overview만 채운다
      2~4문장으로 저장소 목적 · 넓은 기술 구성 · 데이터 저장 방식을 적는다
문맥: README.md · package.json · src/server.ts · src/store.ts
      — 현재 파일로 확인되는 사실만 쓴다
제약: ## Project Overview 외 다른 헤딩은 만들지 않는다
      명령 · API 경로 · 포트 · 초기 상품 · 상태 값 · 결제 실패 세부 동작을 쓰지 않는다
      아직 결정되지 않은 정책을 쓰지 않는다
완료 조건: ## Project Overview만 있고 본문이 2~4문장이다
          사용한 근거 파일과 의도적으로 제외한 정보 종류를 보고한다
```

#### 검증

- [ ] `AGENTS.md`가 repo root에 있습니다.
- [ ] overview가 현재 코드로 확인되는 내용만 담습니다.
- [ ] 아직 없는 정책과 상태를 확정하지 않았습니다.
