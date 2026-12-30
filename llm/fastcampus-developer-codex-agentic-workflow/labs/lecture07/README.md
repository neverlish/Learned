# Lab 07 — 작업별 결정을 도메인 정책으로 승격하기

## 0. 이 랩이 끝나면

- `notes/`의 작업별 결정을 여러 작업에서 다시 읽는 `docs/` 정책으로 승격합니다.
- 상태 전이표의 금지 행을 미래의 거부 테스트와 연결합니다.
- 병렬 조사, Plan mode, 독립 Review, Memory를 끈 blind 확인을 목적에 맞게 사용합니다.
- `docs/order-policy.md`, `docs/payment-policy.md`, `docs/inventory-policy.md`와 root `AGENTS.md` 연결을 완성합니다.
- 앱 코드는 바꾸지 않고 정책 문서가 실제 다음 Task를 안내하는지 증명합니다.

## 1. 시작 전 상태 확인

- Lab 05·06의 `notes/pending-decisions.md`, `notes/order-status-plan.md`, `notes/small-development-workflow.md`가 있어야 합니다.
- root `AGENTS.md`와 `docs/templates/workflow-skeleton.md`가 있어야 합니다.
- 세 정책 문서는 아직 없어야 합니다.
- 이번 lab에서는 `src/`와 `tests/`를 수정하지 않습니다. 실제 구현과 테스트 작성은 이후 Chapter에서 진행합니다.

## 2. 실습 목표와 산출물

| 단계 | 핵심 작업 | Codex 기능 | 결과 |
| --- | --- | --- | --- |
| E1 | 상태와 전환의 근거를 분리 조사하고 정책을 결정합니다. | Subagents | `docs/order-policy.md`의 상태 정의·전환 조건 |
| E2 | 결제와 재고의 책임 경계를 편집 전에 승인합니다. | `/plan` | `docs/payment-policy.md`, `docs/inventory-policy.md` |
| E3 | 관리자 조회 기준을 쓰고 독립적으로 반박합니다. | `/review` | `docs/order-policy.md`의 관리자 조회 기준 |
| E4 | 정책 routing이 이전 대화 없이 작동하는지 확인합니다. | Codex CLI의 `/memories`, `/new` | root `AGENTS.md` 연결과 blind 확인 |

## 3. 실습

### E1. 두 근거를 병렬 조사하고 전이 정책 정하기

상태 전이표는 그림이 아니라 나중에 코드와 테스트가 지켜야 할 규칙입니다. 현재 구현과 승인된 결정을 한 agent가 섞어 읽지 않도록 근거를 두 갈래로 나눕니다.

상태 이름은 `pending`, `paid`, `payment_failed`, `cancelled`, `refunded`로 고정됩니다. 여기서 사람이 판단할 것은 이름을 새로 만드는 일이 아니라 각 상태의 의미와 전환 경계입니다.

#### 설계 질문

- 현재 코드의 상태·삭제 동작과 문서에서 승인된 목표 상태를 구분할 수 있나요?
- 실패 주문 삭제가 감사 추적, 같은 주문의 재시도 식별, 관리자 정산에 미치는 영향을 어떤 근거로 판단하나요?
- 어떤 전환을 허용·금지·보류할 것이며, 특히 `paid` 이후 취소를 어떻게 처리할 것인가요?

#### 실행

Codex에게 읽기 전용 subagent 두 개를 병렬로 요청합니다. 첫 agent는 `notes/`의 결정과 계획을, 둘째 agent는 `src/store.ts`, `src/payments.ts`, `src/admin.ts`의 현재 동작과 실패 주문 삭제의 기술적 대가를 조사합니다. 둘 다 파일을 수정하지 않고 근거 경로와 불일치를 반환해야 합니다.

```text
목표: 두 subagent로 주문 상태 정책의 문서 근거와 코드 근거를 병렬 조사한다.
문맥: agent A는 @notes/pending-decisions.md @notes/order-status-plan.md, agent B는 @src/store.ts @src/payments.ts @src/admin.ts를 읽는다.
제약: 정책을 선택하거나 파일을 수정하지 말고, 두 결과를 섞지 않은 채 근거와 충돌만 보고한다.
완료 조건: 각 결과의 출처와 상태·전환·삭제 영향이 비교 가능하다. 추가 판단 항목: 실패 주문 보존 이유
```

```
paid 이후: paid는 cancelled로 전환하지 않고 금액을 되돌릴때만 refunded로.
cancelled는 결제 전 pending 주문에만.
이유: 결제 성공 뒤에는 금전 처리 이력이 남아야하고 단순 취소랑 환불을 같은상태로 섞으면 안되기 때문
```

```
방금 승인한 상태 의미와 전환 경계를 사용해 docs/order-policy.md를 작성해줘.

상태 정의와 전환 조건을 만들고, 전환표에는 시작 상태·이벤트·종료 상태·허용 여부를 넣어라.

허용하지 않는 전환과 아직 보류한 전환도 생략하지 마라.
src/와 tests/는 수정하지 마라.
```

두 agent의 Task를 직접 열어 실제로 서로 다른 입력을 읽었는지 확인합니다. 통합 결과가 나오면 다음 결정을 말로 확정하고 한 줄 이유를 남깁니다.

- `paid` 이후 취소 또는 환불 경계: `______`
- 그렇게 정한 이유: `______`

결정 뒤 Codex에게 다섯 상태의 의미·진입 조건과 허용·금지·보류 전환표를 `docs/order-policy.md`에 작성하게 합니다. 작성이 끝나면 파일을 처음부터 끝까지 직접 읽습니다. 금지 전환 한 행을 골라 “이 행이 Chapter 3에서 어떤 거부 테스트가 되는가?”를 한 문장으로 설명합니다.

#### 검증

- [ ] 상태 다섯 개에 의미와 진입 조건이 있습니다.
- [ ] 전환표에 시작 상태·이벤트·종료 상태·허용 여부가 있습니다.
- [ ] 허용·금지·보류 전환이 구분되고 사람 결정의 이유가 남아 있습니다.
- [ ] 두 subagent가 독립된 근거를 읽었고 `src/`, `tests/`를 수정하지 않았습니다.

자기점검:

- 금지 전환을 실제 표에 적었나요? 적지 않았다면 미래의 거부 테스트도 사라집니다.
- `payment_failed` 보존 이유를 취향이 아니라 현재 삭제 동작의 기술적 대가로 설명할 수 있나요?
- 전환표가 바로 통과했다면 허용하지 않을 전환까지 충분히 반박했나요?
