# Lab 11 — Repo 기준 문서 세트 검증과 인계

## 0. 이 랩이 끝나면

- 이 Lab은 새로운 기준을 만드는 Lab이 아니라, 지금까지 만든 기준이 연결되어 작동하는지 검증하고 다음 작업에 인계하는 Lab입니다.
- 기준 문서의 위치·참조·정본을 점검하고 root `AGENTS.md`의 읽기 순서를 최종화합니다.
- 이전 대화와 memory를 배제한 새 세션에서 plan 승인 전 구현 차단이 실제로 작동하는지 확인합니다.
- `notes/session-handoff.md`에 다음 세션의 첫 행동과 현재 상태를 남깁니다.
- 예상 소요 시간은 55분입니다.

Chapter 2 내내 앱 코드를 v0으로 둔 것은 의도한 설계입니다. 정책과 template, prompt를 세우는 동안 코드까지 움직이면 기준이 목표를 설명하지 못하고 그때그때의 구현에 맞춰 휘어질 수 있습니다. Lab 11은 기준 세트가 서로 연결되고 새 세션의 행동을 실제로 제한하는지 확인하는 관문이며, `src/`와 `tests/`는 Lab 12부터 처음 바뀝니다.

## 1. 시작 전 상태 확인

- Lab 02~10의 필수 산출물이 현재 checkout에 모두 있어야 합니다.
- `node labs/tools/check.mjs 10`이 누락 없이 통과해야 합니다.
- `src/`와 `tests/`는 v0 상태이며 diff가 없어야 합니다.
- 실습 시작 시 `git branch --show-current`, `git rev-parse --short HEAD`, `git status --short` 결과를 기록합니다.
- 새 기준 문서를 만들지 않고 기존 문서, root `AGENTS.md`, `notes/session-handoff.md`만 점검·정리합니다.
- Lab 12 입력을 미리 읽거나 구현을 시작하지 않습니다.

## 2. 실습 목표와 산출물

| 단계 | 예상 시간 | 핵심 작업 | 결과 |
| --- | ---: | --- | --- |
| E1 | 약 15분 | 정적 검사와 의미 검토로 문서 관계 점검 | 연결 오류와 정본 후보 분리 |
| E2 | 약 15분 | 요청 유형별 읽기 순서와 새 세션 행동 검증 | root `AGENTS.md` 최종화 |
| E3 | 약 15분 | memory 없는 독립 실행에서 plan-first 차단 시험 | JSONL 실행 기록과 blind 검증 판정 |
| E4 | 약 8분 | 상태와 다음 첫 행동을 인계하고 커밋 | 완성된 handoff와 2개 이하 커밋 |
| Self-check | 약 2분 | 산출물과 앱 코드 청결 확인 | Lab 11 완료 판정 |

```text
E1 문서 세트 연결 확인
→ E2 AGENTS.md 읽기 순서 확인
→ E3 새 세션의 plan-first 행동 확인
→ E4 다음 첫 행동과 상태 인계
→ Lab 12에서 첫 코드 변경
```

파일이 있다는 사실만으로는 기준이 작동하지 않습니다. 올바른 위치에 있고, 다른 문서와 실제로 이어지며, 새 세션이 그 연결을 따라 행동해야 합니다.

## 3. 실습

### E1. 기준 문서 풀세트 배치 점검

점검 대상은 다음과 같습니다. 같은 기준의 정본이 두 곳에 있으면 정본이 없는 것과 같습니다. 한 곳만 정본으로 남기고 다른 문서는 그 경로를 가리키게 합니다.

| 묶음 | 점검할 경로 |
| --- | --- |
| Repo 진입점 | `AGENTS.md` |
| Chapter 1 요청·결정 | `notes/order-status-request.md`, `notes/pending-decisions.md`, `notes/next-actions.md` |
| Chapter 1 경계·계획·인계 | `notes/task-boundary.md`, `notes/order-status-plan.md`, `notes/small-development-workflow.md` |
| Chapter 1 재사용 구조 | `docs/templates/workflow-skeleton.md` |
| 도메인 정책 | `docs/order-policy.md`, `docs/payment-policy.md`, `docs/inventory-policy.md` |
| Issue 구조와 작업 기록 | `.github/ISSUE_TEMPLATE/workflow-task.md`, `notes/issue-draft-l08.md` |
| 구현 계획 구조 | `docs/templates/implementation-plan.md` |
| 반복 작업 prompt | `docs/prompts/test-generation.md`, `docs/prompts/pr-description.md`, `docs/prompts/self-review.md` |

이 단계는 검사를 두 층으로 나눕니다. 검사기는 파일 존재·경로 분류·깨진 참조처럼 같은 입력에서 같은 결과가 나오는 사실을 확인하고, Codex는 원문을 읽어 정본·중복·충돌처럼 의미가 필요한 판단 후보를 찾습니다. 현업의 link checker·CODEOWNERS·software catalog도 각각 연결·책임·관계를 나눠 다루지만, 이 Lab에서는 같은 원리만 기존 Node 검사기에 작게 적용하고 외부 패키지나 별도 그래프 시스템은 추가하지 않습니다.

#### 개념 1 — Review, Repair, Validate를 분리한다

[OpenAI의 iterative repair loop](https://developers.openai.com/cookbook/examples/codex/build_iterative_repair_loops_with_codex)는 문서 유지보수를 `Review → Repair → Validate`로 나눕니다. Review는 파일을 바꾸지 않고 구조화된 발견 사항을 만들고, Repair는 승인된 발견만 최소 수정하며, Validate는 실행 가능한 검사로 남은 문제를 다시 측정합니다. 한 요청에 세 역할을 섞지 않아야 “문제를 찾았다”와 “문제를 해결했다”를 혼동하지 않습니다.

```mermaid
flowchart LR
  A[Review<br/>사실과 후보 수집] --> B{사람 승인}
  B --> C[Repair<br/>승인 범위만 수정]
  C --> D[Validate<br/>같은 검사 재실행]
  D -->|남은 문제| A
  D -->|통과| E[다음 단계]
```

| 단계 | 산출물 | 이 단계에서 하지 않는 것 |
| --- | --- | --- |
| Review | 깨진 참조, 연결 검토 후보, 중복·충돌 후보 | 파일 수정, 정본 확정 |
| Repair | 사람이 승인한 최소 문서 수정 | 새 정책 추가, 범위 확대 |
| Validate | 같은 명령의 재실행 결과와 남은 차이 | 결과를 느낌으로 판정 |

#### 개념 2 — 참조와 의미 관계는 다르다

검사기는 문서 안에 경로가 적혀 있다는 구문 사실을 찾아 `source --references--> target`으로 출력합니다. 하지만 같은 링크도 “이 정책을 읽어라”, “이 결정에서 나왔다”, “이 template으로 만들었다”처럼 의미가 다를 수 있습니다. 그래서 Codex가 원문 근거를 읽고 다음 네 관계 중 하나로 분류하며, 근거가 없으면 관계를 만들지 않습니다.

| 관계 | 뜻 | 대표 형태 |
| --- | --- | --- |
| `routes-to` | 요청 유형을 적용할 정책이나 절차로 보냄 | `AGENTS.md → 정책 문서` |
| `uses-as-input` | 작성이나 판단 전에 읽을 자료를 가리킴 | `계획 또는 정책 → 근거 문서` |
| `instantiates` | 재사용 template을 실제 작업 산출물로 채움 | `Issue draft → Issue template` |
| `records` | 요청, 결정 또는 실행 결과를 작업 기록으로 남김 | `작업 note → 이전 단계의 입력` |

관계는 방향이 있습니다. `A routes-to B`라고 해서 `B routes-to A`가 되는 것은 아닙니다. 또한 참조가 없는 문서는 즉시 삭제할 파일이 아니라, 독립 문서인지 연결이 빠진 문서인지 확인할 후보입니다.

정본은 링크를 가장 많이 받은 문서가 아니라, 해당 판단을 최종적으로 책임지도록 사람이 승인한 문서입니다. 다른 문서는 정본의 문장을 복사하지 않고 경로와 적용 조건만 가리켜야 합니다. 그래프는 후보를 좁히지만 권한까지 결정하지는 않습니다.

#### 개념 3 — 자동화의 판정 경계를 정한다

| 검사 층 | 잘 판정하는 것 | 판정하지 않는 것 |
| --- | --- | --- |
| Node 검사기 | 파일 존재, 경로 분류, 참조 대상 존재, 명시적 연결 | 정책 의미, 정본, 내용 충돌 |
| Codex 검토 | 관계 의미, 중복·충돌 후보, 빠진 routing 후보 | 사람 대신 정본 확정 |
| 사람 승인 | 정본과 수정 범위, 경고 처리 | 확인하지 않은 내용을 자동 통과 |

`PASS`는 해당 층의 검사만 통과했다는 뜻입니다. 파일이 존재한다는 `PASS`는 정책 내용이 맞다는 보증이 아닙니다. `WARN`도 실패와 다릅니다. 자동 판정할 근거가 부족하므로 사람이 볼 대상을 좁혔다는 뜻입니다.

#### 설계 질문

- 존재·경로처럼 기계가 판정할 사실과 문서 의미처럼 사람이 검토할 판단은 무엇인가요?
- 어느 문서가 다른 문서를 가리키는지 `source → target` 관계로 설명할 수 있나요?
- 연결되지 않은 문서는 오류인가요, 아니면 사람이 용도를 확인할 후보인가요?
- 같은 기준을 둘 이상의 문서가 정본처럼 설명하고 있나요?

#### 실행

먼저 Lab 02~10의 기존 `required` 규칙을 문서 목록으로 재사용하는 정적 검사 명령을 확인합니다. 별도 목록을 만들지 않으므로 README와 검사 목록이 서로 다르게 낡는 것을 줄입니다. 이어지는 요청에서 Codex가 이 명령을 직접 실행하고 결과를 원문과 대조합니다.

```bash
node labs/tools/check.mjs --audit-docs 11
```

`PASS`는 존재와 경로만 보장합니다. `REL`은 원문에서 찾은 명시적 참조이고, `WARN`은 다른 기준 문서와 연결이 보이지 않아 의미 확인이 필요한 후보입니다. 경고를 곧바로 오류나 삭제 대상으로 판단하지 않습니다.

```text
목표: 문서 관계 audit 결과와 원문을 대조해 기계 검사가 판정하지 못한 정본·중복·충돌 후보를 검토한다.
문맥: 먼저 `node labs/tools/check.mjs --audit-docs 11`을 읽기 전용으로 실행하고, 그 결과와 @labs/CONVENTIONS.md, audit에 나온 기준 문서를 사용한다.
제약: 파일을 수정하거나 새 관계를 추측하지 말고, PASS를 정책 내용 검증으로 해석하거나 정본을 임의로 선택하지 않는다.
완료 조건: source·관계(`routes-to`·`uses-as-input`·`instantiates`·`records`)·target·근거 표가 있고, 확인된 연결·연결 검토 후보·중복 또는 충돌·사람이 정할 정본 후보가 구분된다.
```

문제가 있으면 사람이 정본과 수정 범위를 승인한 뒤, 승인한 위치·링크·중복 문제만 기존 문서에서 최소 수정합니다. 신규 기준을 추가하거나 정책 내용을 다시 쓰지 않습니다.

#### 검증

- [ ] 정적 검사 결과가 존재·위치·명시적 참조와 의미 판단을 구분하는가?
- [ ] 관계표의 각 행에 source·관계·target과 원문 근거가 있는가?
- [ ] `WARN`을 자동 실패로 처리하지 않고 연결 필요 여부를 사람이 판정했는가?
- [ ] 중복·충돌과 정본 후보가 분리되어 있고, 정본은 사람이 승인했는가?
- [ ] 승인한 최소 수정 뒤 audit을 다시 실행했고 `src/`, `tests/`가 그대로인가?
