# Loop Ledger

로컬 Claude Code 트랜스크립트에서 `/loop` 세션의 토큰 사용량을 모아 보는 독립형 대시보드입니다. Node.js 기본 모듈만 사용합니다.

## 실행

```bash
node tools/loop-dashboard/server.mjs
```

브라우저에서 `http://127.0.0.1:3170`을 엽니다. 다른 포트를 쓰려면 `PORT=4000 node tools/loop-dashboard/server.mjs`처럼 실행하세요. 다른 Claude 설정 폴더를 사용하려면 `CLAUDE_CONFIG_DIR=/path/to/.claude`를 지정합니다. 이 경로 아래 `projects/`를 검색합니다.

수집기만 실행하려면 `node tools/loop-dashboard/collect.mjs`, JSON 출력은 `node tools/loop-dashboard/collect.mjs --json`을 사용합니다. 모델별 입력·출력 단가는 `prices.json`에서 설정합니다. 단가가 `null`이거나 없는 모델은 비용을 계산하지 않고 토큰만 표시합니다.

서버는 `127.0.0.1`에만 바인딩하며, API 결과는 요청 시 수집하고 최대 5초 동안 재사용합니다. 브라우저에서 새로고침하면 최신 기록을 읽습니다.
