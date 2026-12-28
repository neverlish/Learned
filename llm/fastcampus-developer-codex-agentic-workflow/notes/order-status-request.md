## 요청 원문

주문 상태는 사업 기준으로 다섯 개가 필요합니다: pending(결제 전) · paid(결제 성공) · payment_failed(결제 실패, 주문 보존 필수) · cancelled(취소) · refunded(환불)

지켜야 할 정책:
1) 재고는 주문 생성이 아니라 결제 성공 시점에 차감한다.
2) 결제가 실패해도 주문을 삭제하지 않고 payment_failed로 보존한다.
3) 관리자 목록에 실패 주문이 실패 정보와 함께 조회되어야 한다.

완료 조건 — 아래가 모두 만족되면 끝난 것으로 봅니다:
- OrderStatus에 payment_failed가 존재한다
- 결제 실패 후에도 GET /orders/:id가 200을 반환하고 status가 payment_failed다
- 실패한 주문의 재고가 차감되지 않은 채 남는다
- npm test와 npm run typecheck가 통과한다

주문 상태 처리 개선해줘

결제 실패 상태 처리해줘

## 확인된 사실

- `OrderStatus` 선언에는 `pending`, `paid`, `payment_failed`, `cancelled`, `refunded`가 있습니다. — `src/store.ts`
- 주문과 상품은 `Map`에 저장되고 결제 시도는 배열에 저장됩니다. — `src/store.ts`
- `POST /orders`는 항목 형식과 상품 존재를 확인하고 `pending` 주문을 저장합니다. 주문 생성 처리에는 재고 차감이 없습니다. — `src/orders.ts`
- `GET /orders/:id`는 저장된 주문을 응답하고, 주문이 없으면 404를 반환합니다. — `src/orders.ts`
- 결제 라우터는 `/orders` 아래에 등록되고, `POST /orders/:id/pay`를 처리합니다. — `src/server.ts`, `src/payments.ts`
- 결제 토큰을 trim한 뒤 `FAIL`로 시작하는지 확인합니다. 실패이면 결제 시도를 기록하고 주문 상태를 `payment_failed`로 바꾸며 402를 반환합니다. 실패 처리에서 주문 Map 삭제는 없습니다. — `src/payments.ts`, `src/store.ts`
- 결제 가능한 상태는 `pending` 또는 `payment_failed`입니다. — `src/payments.ts`
- 성공 처리 전에 주문 항목별 재고를 확인하며, 같은 상품이 여러 항목에 있으면 수량을 합산합니다. 재고가 부족하면 409를 반환합니다. — `src/payments.ts`
- 결제가 성공하면 주문 항목 수량만큼 재고를 차감하고 주문 상태를 `paid`로 바꾸며 성공 시도를 기록합니다. — `src/payments.ts`, `src/store.ts`
- 관리자 목록은 `/admin/orders`에 등록되어 있고, 주문 상태를 그대로 포함합니다. `payment_failed` 주문에는 가장 최근 실패 시도의 금액과 시각을 `paymentFailure`로 포함합니다. — `src/server.ts`, `src/admin.ts`
- 테스트에는 주문 생성 시 재고 유지, 결제 성공 시 차감, 실패 주문 조회와 재고 유지, 관리자 실패 정보, 실패 후 재결제와 중복 결제 차단 검증이 있습니다. — `tests/orders.test.ts`
- `package.json`에는 `test`, `typecheck`, `lint` 스크립트가 정의되어 있습니다. 스크립트 정의는 실행 결과를 뜻하지 않습니다. — `package.json`

## 추정

- “그런데 현재 OrderStatus에는 pending, paid, cancelled 세 개뿐입니다. 지금은 결제가 실패하면 payments.ts가 주문을 Map에서 삭제해버립니다.”라는 E1 문장은 현재 코드와 일치하지 않습니다. 현재 코드 상태를 설명하는 사실로 확인되지 않습니다. — 대조 대상: `src/store.ts`, `src/payments.ts`
- “수정 대상은 다섯 곳입니다.”와 이어지는 파일별 수정 내용은 당시의 변경 제안입니다. 현재 코드에서 동작 일부는 확인되지만, 이 문장만으로 변경 이력이나 제안의 필요성이 확인되지는 않습니다. — 대조 대상: `src/store.ts`, `src/orders.ts`, `src/payments.ts`, `src/admin.ts`, `tests/orders.test.ts`
- “`npm test`와 `npm run typecheck`로 완료 조건을 확인합니다.”는 검증 계획입니다. 코드와 `package.json`만으로 해당 명령의 실행 여부나 통과 여부는 확인되지 않습니다. — 대조 대상: `package.json`
- “새 카드 토큰으로 재결제”는 코드에서 확인되지 않습니다. 결제 시도에 토큰을 보존하거나 이전 토큰과 비교하는 동작은 없습니다. — `src/payments.ts`, `src/store.ts`
- 결제 성공 때 재고가 한 번 차감되고 이미 `paid`인 주문의 재결제가 거부되는 동작은 코드와 테스트에서 확인됩니다. 다만 이것이 업무 정책으로 적절한지는 코드만으로 판단할 수 없습니다. — `src/payments.ts`, `tests/orders.test.ts`
- 상태 목록이 사업 기준에 맞는지, 재고 차감 시점과 실패 주문 보존이 올바른 정책인지는 코드 사실이 아니라 요청에서 정한 정책입니다. — 관련 원문은 `## 요청 원문`에 있습니다.
