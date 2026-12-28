## 다음 작업

1. 관련 파일 후보와 역할을 조사해 정리합니다. `notes/order-status-request.md`의 `## 확인된 사실` 및 `## 추정`을 출발점으로 삼고, `src/server.ts`, `src/store.ts`, `src/orders.ts`, `src/payments.ts`, `src/admin.ts`, `tests/orders.test.ts`, `package.json`을 읽어 각 파일이 주문 상태 흐름과 어떤 관련이 있는지 근거 경로와 함께 기록합니다. 코드는 읽기만 합니다.

2. 현재 동작을 요청 정책과 분리해 흐름 순서대로 정리합니다. `src/orders.ts`, `src/payments.ts`, `src/admin.ts`, `src/store.ts`, `src/server.ts`를 확인 대상으로 삼아 주문 생성, 결제 실패, 결제 성공, 주문 조회, 관리자 조회의 상태·응답·재고 변화를 기록합니다. 정책의 적절성을 판단하거나 구현을 바꾸지 않습니다.

3. 테스트가 다루지 않는 동작을 조사해 목록으로 정리합니다. `tests/orders.test.ts`를 `src/orders.ts`, `src/payments.ts`, `src/admin.ts`와 대조해 테스트된 시나리오와 빠진 시나리오를 구분합니다. 테스트나 앱 코드는 수정하지 않고, 정책 선택이 필요한 항목은 아래 사람 결정 목록에만 둡니다.

## 사람이 정할 지점

아래 항목은 다음 작업의 실행 과제가 아닙니다. 정책 또는 기록 방식의 선택은 사람이 별도로 답해야 합니다. 상세 선택지는 `notes/pending-decisions.md`에 있습니다.

- `payment_failed` 주문 재결제에 같은 토큰을 허용할지, 새 토큰을 요구할지, 재결제를 막을지
- 재결제 성공 후 관리자 목록에 과거 실패 이력을 남길지, 현재 `paid` 상태만 표시할지
- 결제 시점 재고 부족을 409와 주문 상태 유지로 처리할지, `payment_failed` 기록으로 처리할지, 다른 방식으로 처리할지
- E1의 과거 코드 상태 서술을 당시 주장으로 보존할지, 현 상태로 고칠지, 기록에서 뺄지
