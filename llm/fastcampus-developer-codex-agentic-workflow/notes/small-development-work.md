# Small Development Work — 진입 문서

## 현재 작업

주문 결제 실패 요청의 기준 문서와 현재 검증 범위를 인계합니다. 승인된 문서 범위는 정리되어 있지만, 앱·테스트 코드는 변경하지 않았고 검증 명령도 실행하지 않았습니다.

## 문서 세트와 역할

- [`../AGENTS.md`](../AGENTS.md): 모든 repo 작업에 적용되는 지속 지침과 명령 기준입니다. 세부 요청이나 실행 결과의 출처는 아닙니다.
- [`order-status-request.md`](order-status-request.md): 사용자 요청, 완료 조건, 확인된 사실과 추정을 구분해 둔 원문 기준입니다.
- [`pending-decisions.md`](pending-decisions.md): 정책 질문의 상태와 선택 결과를 기록합니다. 질문 2는 결정됐고 나머지 질문은 이번 범위에서 보류 상태입니다.
- [`task-boundary.md`](task-boundary.md): 작업 순서, 사람 확인 게이트, 중단 조건을 기록합니다.
- [`order-status-plan.md`](order-status-plan.md): 관련 파일 후보, 현재 동작, 수정·제외 경계, 테스트·검증 시나리오와 명령 계획을 연결합니다.

## 읽는 순서

1. root `AGENTS.md`는 자동 적용된 지침으로 먼저 따릅니다.
2. [`order-status-request.md`](order-status-request.md)에서 요청 기준과 사실·추정을 구분합니다.
3. [`pending-decisions.md`](pending-decisions.md)에서 선택 완료와 미결 항목을 확인합니다.
4. [`task-boundary.md`](task-boundary.md)에서 게이트와 작업 경계를 확인합니다.
5. [`order-status-plan.md`](order-status-plan.md)에서 현재 계획 범위와 검증 상태를 확인합니다.

## 현재 멈춘 지점

- 질문 2의 선택은 `paid` 상태와 과거 실패 이력·관리자 실패 사유 정보를 함께 표시하는 것입니다. 재결제 조건, 재고 부족 처리, E1 과거 기록 처리는 미결이며 plan에서 제외돼 있습니다.
- E3 추가 결정은 현재 기록된 요구와 동작의 차이가 확인되지 않아 앱 코드와 테스트를 변경하지 않는 범위입니다.
- E4 검증 계획에는 재결제 성공 후 관리자 실패 사유 정보 확인이 들어 있지만, 기록상 기존 테스트는 이 결과를 직접 확인하지 않습니다. 테스트·타입 검사 명령의 통과 결과도 아직 없습니다.

## 다음 작업

먼저 [`order-status-plan.md`](order-status-plan.md)의 승인 범위와 테스트 검증 공백을 기준으로 다음 작업의 파일 변경 권한을 분명히 합니다. 현재 문서 범위만으로는 앱 또는 테스트 코드를 변경하거나 검증 완료를 주장하지 않습니다.

## 아직 하지 않을 일

- 미결 정책 질문의 답을 추정하거나 선택하지 않습니다.
- 별도 범위 승인 없이 `src/` 또는 `tests/`를 수정하거나 테스트 명령을 실행하지 않습니다.
- E2의 재사용 workflow template과 E3의 Codex surface 배경은 이 진입 문서에 작성하지 않습니다. 이 산출물은 별도 작업으로 남깁니다.
