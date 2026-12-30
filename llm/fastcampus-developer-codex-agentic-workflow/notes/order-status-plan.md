## 관련 파일 후보

- `src/payments.ts` — 기능 수정 후보. 결제 상태와 결제 시도, 재고 처리 흐름이 있어 요청과 직접 연결됩니다.
- `src/store.ts` — 기능 수정 후보. 주문 상태 타입과 상품·주문·결제 시도 저장 구조를 정의합니다.
- `src/orders.ts` — 기능 수정 후보. 주문 생성과 조회를 처리해 주문 상태 흐름과 연결됩니다.
- `src/admin.ts` — 기능 수정 후보. 관리자 주문 응답과 실패 정보를 구성합니다.
- `tests/orders.test.ts` — 검증 변경 후보. 주문·결제·관리자 동작의 테스트를 담고 있습니다.
- `src/server.ts` — 탐색 전용. 주문·결제·관리자 라우터 연결을 확인할 수 있습니다.
- `package.json` — 검사 범위 근거. 테스트·lint·typecheck 명령을 정의합니다.

## 현재 동작

### 결제 성공

- **시작 조건:** 주문이 `pending` 또는 `payment_failed`이고 총액이 양수이며, 비어 있지 않은 문자열 토큰이 `FAIL`로 시작하지 않고 상품별 합산 요청량을 충족하는 재고가 있습니다.
- **응답:** HTTP 기본값 200, `{ ok: true, order }`.
- **처리 후 상태:** 주문 상태는 `paid`입니다.
- **저장:** 주문은 `orders` Map에 남고 성공 결제 시도가 `paymentAttempts` 배열에 추가됩니다.
- **재고:** 주문 항목 수량만큼 차감됩니다.
- **후속 조회:** `GET /orders/:id`는 저장된 주문을 반환하며 응답 상태는 기본 200입니다.
- **코드 근거:** `src/payments.ts:20-38, 40-52, 68-77, 115-121`; `src/orders.ts:71-80`; `src/store.ts:41-43`.

### 결제 실패

- **시작 조건:** 주문이 `pending` 또는 `payment_failed`이고 총액이 양수이며, trim한 토큰이 `FAIL`로 시작합니다. 이 분기는 재고 확인보다 먼저 실행됩니다.
- **응답:** HTTP 402, `{ ok: false, status: "payment_failed" }`.
- **처리 후 상태:** 주문 상태는 `payment_failed`입니다.
- **저장:** 주문은 `orders` Map에 남고 실패 결제 시도가 `paymentAttempts` 배열에 추가됩니다.
- **재고:** 차감되지 않습니다.
- **후속 조회:** `GET /orders/:id`는 `payment_failed` 주문을 반환합니다. 관리자 목록은 이 상태의 주문에 가장 최근 실패 시도 정보가 있으면 금액과 시각을 포함합니다.
- **코드 근거:** `src/payments.ts:25-33, 97-112`; `src/orders.ts:71-80`; `src/admin.ts:16-29, 32-40`; `src/store.ts:41-43`.

### 재고 부족

- **시작 조건:** 주문이 `pending` 또는 `payment_failed`이고 총액이 양수이며, 유효한 비실패 토큰을 사용했지만 상품별 합산 요청량보다 재고가 적거나 상품을 찾지 못합니다.
- **응답:** HTTP 409, `{ ok: false, message: "Insufficient stock" }`.
- **처리 후 상태:** 분기 직전 주문 상태인 `pending` 또는 `payment_failed`가 유지됩니다.
- **저장:** 기존 주문은 Map에 남습니다. 이 분기에서는 새 결제 시도를 추가하지 않습니다.
- **재고:** 차감되지 않습니다.
- **후속 조회:** `GET /orders/:id`는 기존 상태의 주문을 반환합니다. 이전 상태가 `payment_failed`였다면 그 상태와 기존 결제 시도 기록이 남아 있습니다.
- **코드 근거:** `src/payments.ts:36-53, 115-117`; `src/orders.ts:71-80`; `src/store.ts:41-43`.
