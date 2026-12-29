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

### E2. Before Editing과 Commands 작성하기

#### 설계 질문

- 이전 lab에서 확인한 실패 중 어떤 행동을 작업 시작 기준으로 바꿔야 하나요?
- 변경 전에 어떤 자료와 코드를 우선 탐색해야 하나요?
- 실제 package scripts와 모델이 제안한 명령을 어떻게 구분할까요?
- 조사 결과 중 매번 적용할 기준과 Skill·Hook 후보를 어떻게 나눌까요?

#### 실행

1. 같은 Codex Task에서 두 subagent에게 읽기 전용 조사를 병렬로 맡깁니다. 한쪽은 Lab 02·03 notes에서 반복하지 말아야 할 실패, 사람 결정, 작업 전 확인 행동을 찾고, 다른 쪽은 root `README.md`, `labs/CONVENTIONS.md`, `package.json`, 관련 코드와 테스트에서 탐색 경로·실제 명령·완료 증거를 찾습니다.
2. 메인 Codex가 두 결과를 `발견한 기준 · 근거 · 필요한 행동 · 적용할 AGENTS.md 섹션`으로 연결한 공용 근거표를 대화에 남기게 합니다. E3의 `Rules`와 E4의 `Before Final Response` 후보도 이때 분류하되 최종 문장은 미리 쓰지 않습니다.
3. `$openai-docs`를 한 번 사용해 후보가 작은 repo 지침, 재사용 Skill, 기계적 Hook 중 어디에 해당하는지 검토합니다. 이번 repo에서 매번 적용할 항목만 `AGENTS.md` 후보로 남깁니다.
4. 메인 Codex가 공용 근거표 중 E2 항목만 사용해 `## Before Editing`과 `## Commands`를 작성하게 합니다. 기존 `Project Overview`와 다른 파일은 보존하고 E3·E4는 시작하지 않습니다.
5. Codex가 diff와 `package.json` scripts를 비교해 결과를 보고하게 합니다. 문제가 있으면 틀린 항목만 지적해 해당 섹션을 최소 수정합니다.

```
Lab 04 E2를 시작한다. E2부터 E4까지 재사용할 근거를 두 subagent로 병렬 조사해줘.
아직 AGENTS.md는 수정하지 마라.
첫 번째 agent: Lab 1~3 notes에서 반복하지 말아야 할 실패, 사람 결정, 작업 전 확인 행동을 찾아라.
두 번째 agent: root README.md, labs/CONVENTIONS.md, package.json, src/, tests/에서
탐색 경로, 실제 실행·검증 명령, 완료 증거를 찾아라.
각 결론에는 근거 파일과 활용할 AGENTS.md 섹션을 붙여라.
```

```
두 조사 결과를 notes/agents-guidance-l04.md에 공용 근거로 정리해줘.
항목마다 발견한 문제 또는 기준 · 근거 파일 · 필요한 Codex 행동 · 적용할 AGENTS.md 섹션을 남겨라.
AGENTS.md 최종 문장을 미리 작성하지 말고, 특정 주문 요청에만 해당하는 내용은 따로 구분해라.
```

```
$openai-docs
notes/agents-guidance-l04.md 항목을 repo AGENTS.md 지속 기준 / 긴 반복 절차의 Skill 후보 /
기계적 차단이 필요한 Hook 후보로 판정해줘. AGENTS.md를 작게 유지하는 기준을 적용하고 파일은 수정하지 마라.
```

```
notes/agents-guidance-l04.md와 방금 받은 openai-docs 검토 결과를 사용해 root AGENTS.md의 E2 범위를 작성해줘.
기존 Project Overview는 보존하고 E3·E4 내용과 다른 파일은 수정하지 마라.
```

```
E2 결과를 검증해줘. AGENTS.md diff와 Commands를 package.json scripts에 대조하고,
존재하지 않는 파일·명령 참조와 E3·E4 내용의 선행 작성을 확인해라. 파일은 수정하지 말고 결과만 보고해줘.
```

#### 검증

- [ ] 두 섹션이 존재합니다.
- [ ] 두 subagent의 결론이 근거 파일 및 사용할 섹션과 연결된 공용 근거표로 남았습니다.
- [ ] `$openai-docs` 검토는 한 번만 수행했고, Skill·Hook 후보를 `AGENTS.md`에 복제하지 않았습니다.
- [ ] `Before Editing`에 `labs/CONVENTIONS.md` 참조와 관련 코드·테스트를 찾는 기준이 있습니다.
- [ ] package.json에 없는 명령을 만들지 않았습니다.
- [ ] `Project Overview`를 보존했고 E3·E4 내용을 미리 작성하지 않았습니다.
