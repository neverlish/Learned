---
source_url: https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban-worker-lanes
ingested: 2026-06-30
sha256: 433af233ef18978efe68dda001af12955b9631576bdc4586fd77968a8c7ca524
---
A worker lane is a class of process routed by the Kanban dispatcher. The assignee string maps to a Hermes profile or registered external lane. Hermes Kanban owns lifecycle truth: ready -> running -> blocked/done/archived. Workers execute the task and must terminate with kanban_complete or kanban_block; otherwise the run is treated as crashed/timed out. For code-changing work, a review-required block convention can be used, with durable metadata written first as a kanban_comment. Logs, events, run history, and comments form the audit trail.