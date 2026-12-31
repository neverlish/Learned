# Lab 12 — 다중 파일 변경: 계획에서 diff 확인까지

## 0. 이 랩이 끝나면

- Chapter 3을 시작하며, 처음으로 `src/`와 `tests/`를 변경합니다.
- 여러 파일의 변경을 상태 변화별로 계획하고 승인 단계와 diff를 대조하며, `notes/plans/l12-inventory-after-payment.md`와 `notes/diff-review-l12.md`를 남깁니다.
- 예상 소요 시간은 45분입니다.

Chapter 2에서 준비한 Issue·정책·plan·self-review를 처음 실제 코드 변경에 사용합니다. 이번 Lab의 중심은 **다중 파일 변경을 승인 가능한 작은 단계로 나누고 실제 diff·검증과 대조하는 것**입니다.

## 1. 시작 전 상태 확인

- `notes/session-handoff.md`의 **다음 세션의 첫 행동**과 남은 사람 결정을 확인합니다.
- handoff의 branch·HEAD·변경 파일을 현재 Git 상태와 대조합니다.
- root `AGENTS.md`, 위치 규약, 세 정책, plan template과 self-review prompt가 있어야 합니다.
- 이번 입력은 `labs/lecture12/inputs/l12-issue.md`입니다. E2 승인 전에는 `src/`와 `tests/`를 변경하지 않습니다.

시작할 때 현재 브랜치·HEAD·작업 트리를 확인하고, 기존 변경과 이번 Lab의 변경을 구분합니다.

이번 구현에 필요한 미결 상태·응답·실패 정보가 있으면 E2 승인 전에 사람이 결정합니다. 결정되지 않았다면 구현 완료로 표시하지 않습니다.

## 2. 실습 목표와 산출물

현재 코드와 목표를 구분합니다. 목표 동작은 제공 Issue의 Acceptance Criteria이며, 세부 판단은 정책 원문으로 확인합니다.

| 파일 | 현재 코드의 사실 | 이번 목표 또는 보존 경계 |
| --- | --- | --- |
| `src/orders.ts` | 생성 시 `product.stock -= item.quantity`; 재고 부족 검사 없음 | 부족 주문은 저장 전 거절, 생성만으로 재고 감소 없음 |
| `src/payments.ts` | 실패 시 시도 기록 뒤 `orders.delete(orderId)` | 성공 결제 뒤에만 재고 감소, 실패 주문과 시도 기록 보존 |
| `src/store.ts` | 상태는 `pending \| paid \| cancelled`; 실패 상태 없음 | 승인된 주문 정책에 맞는 실패 상태를 저장 가능하게 함 |
| `src/admin.ts` | `deriveDisplayStatus()`가 결제 시도 기록으로 표시 상태를 파생 | 이번 변경에서 수정하지 않음: Lab 18 VOC의 기준선 |

현재 테스트는 응답 형태 중심입니다. 이번에는 상태·재고·저장된 주문·시도 기록까지 확인합니다. 관리자 표시와 payments·admin의 기존 예외 fallback은 변경하지 않습니다.

| 단계 | 핵심 개념 | 핵심 작업 | 결과 |
| --- | --- | --- | --- |
| E1 | 요구사항과 근거의 연결 | Plan mode로 Issue를 분석하고 plan의 첫 세 영역을 저장 | 실제 구현 계획의 첫 세 영역 |
| E2 | 작은 변경 단위와 승인 경계 | Plan mode로 Steps·검증·경계를 검토한 뒤 저장하고 승인 | 범위와 무변경 증거를 갖춘 승인 기록 |
| E3 | 파일·동작·검증의 대조 | 승인 범위 구현, review pane의 diff 대조와 self-review | 코드·테스트와 diff review 초안 |
| E4 | Scope guard와 재승인 | 범위 판단, 검증 기록과 커밋 | 완성된 diff review와 완료 커밋 |
| Self-check | 완료 증거의 일치 | 누적 산출물과 앱 검사 확인 | Lab 12 완료 판정 |

```mermaid
flowchart TD
  A["handoff・이번 Issue・정책"] --> B["E1 근거와 변경 후보 연결"]
  B --> C["E2 Steps・검증・경계 계획"] --> D{"사람 구현 승인"}
  D -->|미결 또는 근거 부족| H["멈춤・필요한 사람 결정 확인"]
  D -->|승인| E["E3 한 Step 구현・검증・diff 대조"]
  E --> F{"승인 범위 안인가?"}
  F -->|예・다음 Step 있음| E
  F -->|아니오| G["E4 범위 판단・재승인 또는 분리・되돌리기"]
  G -->|계속하기로 승인| C
  G -->|결정 보류| H
  F -->|예・Steps 완료| I["E3 읽기 전용 self-review"]
  I --> J["E4 Scope guard 판단・최종 검증・기록・staged diff 확인"] --> K{"차단 문제가 해결됐는가?"}
  K -->|예| L["완료 커밋・Self-check・Lab 13 기준선"]
  K -->|아니오| H
```

정상 흐름은 E1 → E2 → E3 → E4입니다. 예상 밖 변경을 발견하면 다음 Step을 멈추고 E4에서 재승인·분리·되돌리기·보류를 판단합니다.

## 3. 실습

### E1. Issue를 계획으로 옮기기

#### 설계 질문

- 각 Acceptance Criteria가 어떤 정책·관찰 결과로 연결되며, handoff의 미결 중 무엇이 영향을 주나요?
- 먼저 읽을 파일과 변경 후보는 왜 다르며, 각 파일은 무엇을 책임지나요?

#### 판단 기준

- Goal은 Issue 완료 기준을 응답·상태·재고·이력처럼 관찰 가능한 결과로 바꿉니다.
- `Files to Read First`는 조사 근거, `Files to Change`는 승인받을 변경 후보입니다.
- 변경 후보마다 어떤 완료 기준과 정책 때문에 필요한지 설명할 수 있어야 합니다.
- 현재 코드와 목표 정책을 구분하고, 미결 항목은 임의로 채우지 않습니다.
- 계획 저장은 구현 승인이 아닙니다.

#### 실행

Composer에서 `/plan`으로 Plan mode에 들어간 뒤 아래 요청을 보냅니다. 이 단계에서는 자료를 읽고 제안만 받으며 파일을 수정하지 않습니다.

```text
다음 자료로 이번 구현 계획의 첫 세 영역을 제안해줘: @notes/session-handoff.md, @labs/lecture12/inputs/l12-issue.md, @docs/templates/implementation-plan.md
@docs/order-policy.md @docs/payment-policy.md @docs/inventory-policy.md와 현재 코드·테스트를 근거로 Goal, Files to Read First, Files to Change만 작성해라.
plan의 `Goal` 영역에는 Issue 완료 기준과 관찰 가능한 결과를 연결해라.
`Files to Read First`에는 정책·기존 테스트와 읽는 이유를,
`Files to Change`에는 파일별 변경 이유·책임을 적어라.
미결은 미결로 표시하고 파일은 수정하지 마라.
```

```
goal - "재고가 부족한 주문은 저장되거나 재고가 바뀌기 전에 거절된다." - 주문 하나에 여러 상품이 담길때 다른 상품은 충분한데 한 상품만 모자라면 어떻게 할지 구체적인 계획을 세워야한다
```

```
이 피드백까지 반영해서 notes/plans/l12-inventory-after-payment.md에 저장해. 나머지 다섯 영역은 template 안내만 유지합니다. src/·tests/는 변경하지 않습니다.
```

- Plan mode 종료 후 확인한 첫 세 영역을 `notes/plans/l12-inventory-after-payment.md`에 저장합니다. 나머지 다섯 영역은 template 안내만 유지합니다.
- 계획 저장만 허용하며 `src/`·`tests/`는 변경하지 않습니다. 구현 승인은 E2에서 별도로 진행합니다.

#### 검증

- [ ] Plan mode에서 파일 수정 없이 제안을 검토한 뒤, plan에 여덟 영역을 저장하고 첫 세 영역만 채웠는가?
- [ ] Goal이 Issue의 각 동작 완료 기준과 관찰 가능한 결과를 연결하고, 정책 근거와 미결을 구분하는가?
- [ ] 읽을 파일에 정책·현재 테스트와 이유가 있고, 변경 후보에서 완료 기준·조사 근거·파일 책임으로 돌아갈 수 있는가?
- [ ] handoff의 관련 미결 항목이 보이고, `src/`와 `tests/`는 그대로인가?
