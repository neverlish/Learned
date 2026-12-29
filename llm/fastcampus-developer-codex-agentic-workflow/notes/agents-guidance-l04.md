# Lab 04 E2~E4 공용 근거

이 문서는 Lab 1~3 notes와 현재 저장소 파일에서 확인한 재사용 근거를 모은다. `AGENTS.md`에 넣을 최종 문장을 미리 작성하지 않는다. 아래 섹션 이름은 근거를 배치할 위치를 가리키는 제안이다.

## 공용 근거

### 1. 실패 패턴과 방지 기준

- **발견한 문제 또는 기준:** 세션 설명과 결정이 사라지고, 미정 정책을 임의로 확정하고, 검수 근거나 실행 결과를 남기지 않으며, 대화 결과를 다시 쓸 작업 자산으로 남기지 않는 패턴을 피한다. 실습 중 미검증 diff를 `main`에 섞거나 미커밋 변경을 둔 채 브랜치를 전환하는 경우도 피한다.
- **근거 파일:** `labs/lecture01/README.md` §0, §5; `labs/lecture02/README.md` §5.
- **필요한 Codex 행동:** 설명·정책·검증 결과를 서로 구분해 기록하고, 변경 전후 상태를 확인한다. 검증되지 않은 변경을 완료로 취급하지 않는다.
- **적용할 AGENTS.md 섹션:** `## Common Failure Modes`, `## Working Rules`.

### 2. 사람 결정과 승인 지점

- **발견한 문제 또는 기준:** 구현에 영향을 주는 정책을 대화 속 추정이나 기존 코드만으로 확정하지 않는다. 사람 확인이 필요한 결정과 승인 전 정지 조건을 구분한다.
- **근거 파일:** `labs/lecture01/README.md` §2 E2; `labs/lecture02/README.md` §2 E3 및 §5; `labs/lecture03/README.md` §2 E3 및 Human Gate 지침; `notes/pending-decisions.md`; `notes/task-boundary.md` §Human Gate, §아직 하지 말 것.
- **필요한 Codex 행동:** 정책 질문을 식별해 선택지를 제시하고, 답이 필요한 경계에서는 답을 기다린다. 승인이 있기 전에는 해당 결정에 의존하는 계획이나 변경을 진행하지 않는다.
- **적용할 AGENTS.md 섹션:** `## Human Decisions` 또는 `## Approval Gates`.

### 3. 작업 시작 전 확인과 사실 분리

- **발견한 문제 또는 기준:** 기대한 시작 상태와 실제 상태가 다를 수 있고, 요청·코드 사실·추정·정책이 쉽게 섞인다. 관련 입력과 기존 작업 상태를 먼저 확인해야 한다.
- **근거 파일:** `labs/lecture01/README.md` §1; `labs/lecture02/README.md` §1, §2 E2; `labs/lecture03/README.md` §1; `notes/order-status-request.md` §확인된 사실, §추정; `notes/next-actions.md` §다음 작업.
- **필요한 Codex 행동:** 관련 notes와 해당 Lab의 시작 상태·완료 조건을 읽고, 현재 변경 상태와 작업 경계를 확인한다. 코드 동작은 구현 파일 및 테스트와 대조하고, 확인된 사실·추정·정책을 구분한다. 시작 상태가 다르면 무단으로 덮어쓰거나 다음 단계로 넘어가지 않는다.
- **적용할 AGENTS.md 섹션:** `## Before Starting` 또는 `## Repository Workflow`.

### 4. 저장소 탐색 경로와 산출물 위치

- **발견한 문제 또는 기준:** 탐색은 실습 지도와 해당 Lab의 시작 상태·산출물부터 시작하고, 요청에 관련된 코드와 테스트로 이어진다. 장기 기준, 현재 작업 기록, 플랫폼 설정은 서로 다른 위치에 둔다. `labs/`는 교재·입력이며 실습 중 수정하지 않는다.
- **근거 파일:** `INTRO.md` §1, §2; `labs/README.md`; `labs/CONVENTIONS.md` §세 위치의 역할, §변경 규칙; `src/server.ts`; `src/orders.ts`; `src/payments.ts`; `src/admin.ts`; `src/store.ts`; `tests/orders.test.ts`.
- **필요한 Codex 행동:** 전체 Lab 지도와 대상 Lab 안내를 읽고, 서버 연결 구조를 출발점으로 관련 소스와 테스트를 살핀다. 산출물은 규약에 맞는 저장소 위치에 두고 `labs/` 파일은 수정하지 않는다.
- **적용할 AGENTS.md 섹션:** `## Exploration` 또는 `## Before Editing`.

### 5. 명령과 검증 증거

- **발견한 문제 또는 기준:** 저장소 스크립트 정의, 문서에 적힌 명령, 실제 실행 결과는 서로 다른 증거다. 명령이 존재한다는 사실만으로 실행 또는 통과를 주장할 수 없다.
- **근거 파일:** `package.json` `scripts`; `INTRO.md` 빠른 시작, 개발 서버, 환경 점검, 개발 명령; 각 `labs/lectureNN/README.md`의 Self-check.
- **필요한 Codex 행동:** 작업에 맞는 명령을 선택해 실제 실행하고 종료 결과를 남긴다. Lab self-check와 package script를 구분해 보고한다. 실행하지 않은 명령이나 확인하지 않은 통과 결과는 완료 근거로 쓰지 않는다.
- **확인 가능한 명령:** `package.json`에는 `npm run dev`, `npm start`, `npm test`, `npm run lint`, `npm run typecheck`가 정의되어 있다. `INTRO.md`에는 `npm install`, `node labs/tools/check.mjs env`, `node labs/tools/check.mjs NN`이 문서화되어 있다. 이 목록 자체는 실행 결과를 뜻하지 않는다.
- **적용할 AGENTS.md 섹션:** `## Commands`, `## Verification`.

### 6. 완료 증거와 멈춤·보고

- **발견한 문제 또는 기준:** 완료 여부는 각 Lab의 완료 기준과 검증 결과로 판단해야 한다. 정보 부족, 범위 초과, 검증 불가를 판정할 수 없으면 진행을 멈추고 필요한 재개 정보를 남긴다.
- **근거 파일:** `labs/lecture02/README.md` §2 E4 및 §4; `labs/lecture03/README.md` §2 E4; `notes/task-boundary.md` §멈춤 조건; `INTRO.md` §1; `labs/CONVENTIONS.md`.
- **필요한 Codex 행동:** 해당 작업의 완료 조건에 연결된 증거를 확인하고, 변경 대상·검증 명령·실행 결과를 보고한다. 막힌 경우 완료로 표시하지 않고 완료 지점, 중단 이유, 재개에 필요한 입력이나 결정을 남긴다.
- **적용할 AGENTS.md 섹션:** `## Completion Criteria`, `## Verification`, `## Stop Conditions`.

## 특정 주문 상태 요청에만 해당하는 맥락

아래는 `notes/order-status-request.md`와 관련 Lab notes에 묶인 예시다. 다른 작업의 보편 정책으로 일반화하지 않는다.

### 1. 주문 상태 요청에서 미결정으로 남긴 항목

- **발견한 문제 또는 기준:** 재결제 조건, 관리자 목록의 과거 실패 이력 표시, 결제 시점 재고 부족 처리, E1의 현재 코드 서술을 보존·수정·제외할지는 사람 결정으로 남아 있다.
- **근거 파일:** `notes/pending-decisions.md` §결정이 필요한 질문; `notes/task-boundary.md` §Human Gate; `notes/order-status-request.md` §추정.
- **필요한 Codex 행동:** 이 질문을 기존 코드의 동작만으로 정책 확정하지 않는다. 주문 상태 작업을 이어갈 때 해당 질문의 답이 필요한 단계에서 사람 확인을 요청한다.
- **적용할 AGENTS.md 섹션:** `## Human Decisions` 또는 `## Approval Gates`.

### 2. 주문 요청의 사실·검증 구분

- **발견한 문제 또는 기준:** `notes/order-status-request.md`에는 주문 흐름 관련 확인 사실과 미확인 추정이 함께 정리되어 있다. 완료 조건에는 테스트 및 타입 검사 통과가 포함되어 있으나, 명령이 계획에 적혔다는 사실만으로 통과가 확인되지는 않는다.
- **근거 파일:** `notes/order-status-request.md` §요청 원문, §확인된 사실, §추정; `notes/next-actions.md` §다음 작업; `package.json`; `src/`; `tests/orders.test.ts`.
- **필요한 Codex 행동:** 후속 주문 상태 작업에서는 notes의 사실을 소스·테스트와 대조하고, 완료 조건별 증거를 확인한다. 검증 명령은 실제 실행한 경우에만 실행 결과와 함께 보고한다.
- **적용할 AGENTS.md 섹션:** `## Exploration`, `## Verification`, `## Completion Criteria`.
