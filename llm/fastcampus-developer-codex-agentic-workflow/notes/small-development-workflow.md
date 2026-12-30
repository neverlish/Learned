# Small Development Workflow — 진입 문서

## 현재 작업

E1 문서 세트와 E2 workflow skeleton을 바탕으로, 작업 묶음별 Codex surface 선택과 handoff 경계를 정리했습니다. **E3 surface 배정은 완료·승인 상태**입니다. 이 문서는 기준 자료로 연결하고, 요청·결정·계획의 상세 내용을 복제하지 않습니다.

Codex CLI는 `AGENTS.md`와 `package.json`이 있는 저장소 root에서 시작합니다. 이 위치를 기준으로 이 문서의 상대 경로를 해석하고 root `AGENTS.md`를 적용합니다. 향후 구현 작업이 별도로 승인되면, 구현에 착수하기 전에 `AGENTS.md`의 `Before Editing` 절차를 따릅니다. 먼저 `labs/CONVENTIONS.md`, `README.md`, `src/server.ts`와 작업 관련 모듈·저장소·테스트를 확인하고, 관련 notes 및 계획 문서와 대조합니다.

## 문서 세트와 읽는 순서

1. [`../AGENTS.md`](../AGENTS.md): 저장소 전반의 지속 지침과 명령 기준입니다.
2. [`../docs/templates/workflow-skeleton.md`](../docs/templates/workflow-skeleton.md): 재사용할 8개 workflow 섹션의 책임·작성 질문·완료 판정입니다.
3. [`order-status-request.md`](order-status-request.md): 사례 요청과 확인 사실·추정을 구분한 원문 기준입니다.
4. [`pending-decisions.md`](pending-decisions.md): 사람 결정과 미결 항목의 상태 기준입니다.
5. [`task-boundary.md`](task-boundary.md): 작업 게이트, 경계, 정지 조건 기준입니다.
6. [`order-status-plan.md`](order-status-plan.md): 사례의 현재 동작, 승인 범위, 검증 계획과 공백 기준입니다.

## 승인된 surface 연결

| 작업 묶음과 workflow 섹션 | Primary surface | 입력 | 산출물 또는 증거 | 사람 확인 지점 | Handoff |
|---|---|---|---|---|---|
| 요청과 맥락 정리 — 요청 원문·관련 맥락 | Desktop App | 요청과 완료 조건, workflow skeleton, 연결된 기준 문서와 저장소 지침 | 요청·완료 조건의 출처, 자료 역할·읽는 순서, 입력 누락 | 원문과 해석이 분리됐는지, 빠진 입력을 추측으로 채우지 않았는지 확인 | 코드 근거가 필요하면 조사 범위와 자료를 CLI에 넘김 |
| 현재 상태 조사 — 현재 파악·현재 동작 | Codex CLI | 정리된 요청·맥락, 조사 대상 파일, 허용된 읽기·실행 범위 | 파일 근거가 연결된 사실·동작·추정·미확인 사항, 실행 시 명령과 결과 | 사실과 정책을 섞지 않았는지, 범위와 권한을 지켰는지 확인 | 근거와 미결 질문을 Desktop App의 사람 결정·범위 검토로 넘김 |
| 결정과 범위 확정 — 결정 필요 사항·수정 계획 | Desktop App | 조사 결과, 미결 질문, 기존 결정·작업 경계 자료 | 결정·보류 상태의 링크, 승인된 변경·제외 범위와 완료 경계 | 사람은 정책 질문과 변경 범위·파일 권한을 확인. 미결 결정을 대신 확정하지 않음 | 변경 승인이 명시된 경우에만 범위와 검증 기준을 CLI에 넘김 |
| 검증과 다음 단계 — 검증 기준·다음 단계 | Codex CLI; 결과 검토는 Desktop App | 승인된 시나리오·통과 기준·정지 조건, 검증 대상과 실행 권한 | 실행 명령·결과·근거, 통과·실패·미실행 상태, 남은 공백과 재개 위치 | 실행 전 권한·범위와 실행 후 증거를 확인. 미실행 검증을 통과로 표시하지 않음 | 결과와 재개 지점을 Desktop App에서 검토해 다음 작업자에게 넘김. 다음 surface가 필요 없으면 handoff 없이 종료 |

Browser는 확인할 화면이나 로컬 웹앱 렌더링이 있을 때만 보조 surface로 사용합니다. Computer Use는 파일·명령 출력이나 구조화된 연동으로 확인하기 어려운 GUI 작업에서만 고려합니다. 예약 실행은 수동 검증이 안정되고 반복 필요가 확인된 뒤 후보로 검토합니다. 이들 surface는 기본 단계 배정이 아닙니다.

공식 역할과 제약: [ChatGPT desktop app](https://learn.chatgpt.com/docs/app), [Codex CLI](https://learn.chatgpt.com/docs/codex/cli), [Browser](https://learn.chatgpt.com/docs/browser), [Computer Use](https://learn.chatgpt.com/docs/computer-use), [Scheduled tasks](https://learn.chatgpt.com/docs/automations).

## 현재 멈춘 지점

- E3는 작업 묶음별 primary surface, 입력, 결과 증거, 사람 확인 지점과 handoff 경계가 승인되어 이 문서에 반영됐습니다.
- 이 승인은 실제 workflow 실행, 앱·테스트 변경, 검증 명령 실행, 예약 작업 생성 권한을 부여하지 않습니다.
- 현재 구현 불가 상태는 Lab 06의 의도된 차단이며 유지합니다. 별도의 구현 승인과 구체적인 작업 범위가 생기기 전에는 앱·테스트 변경이나 검증 명령 실행을 시작하지 않습니다.
- 후속 사례 작업의 현재 범위와 미결 사항은 [`order-status-plan.md`](order-status-plan.md), [`pending-decisions.md`](pending-decisions.md), [`task-boundary.md`](task-boundary.md)에서 확인합니다.

## 다음 작업

별도로 지정된 다음 작업 요청이 오면 1번 작업 묶음부터 시작하고, 해당 단계의 승인된 handoff만 사용합니다. 현재 자료에는 E3 이후의 구체적인 E4 요청이나 작업 범위가 지정되어 있지 않으므로 다음 구현·검증 과제를 미리 정하지 않습니다.

## 아직 하지 않을 일

- 요청·정책 결정·작업 계획의 상세 답을 이 진입 문서에 복사하거나 미결 내용을 추정하지 않습니다.
- 새 요청과 권한 확인 없이 `src/` 또는 `tests/`를 변경하거나 검증 명령을 실행하지 않습니다.
- 반복 필요와 수동 검증 안정성이 확인되기 전에 Scheduled task를 만들지 않습니다.
- workflow 단계에 Browser 또는 Computer Use를 기본 surface로 강제 배정하지 않습니다.
