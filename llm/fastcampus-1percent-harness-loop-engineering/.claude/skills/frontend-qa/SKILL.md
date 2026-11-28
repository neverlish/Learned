---
name: frontend-qa
description: Run an independent, fresh-context QA review of frontend changes against the repository's design tokens, PRD, and rendered behavior.
disable-model-invocation: true
context: fork
agent: frontend-qa
background: false
---

Run the `frontend-qa` subagent now. This skill is intentionally executed in a new subagent context: do not include the parent conversation, implementation summary, or assumptions about the worker's changes. The agent must discover and verify the scope from repository evidence.

Review scope supplied by the user (if any):

$ARGUMENTS

Have the agent determine the task's changed frontend files from Git (staged, unstaged, and untracked changes), then review only those files. Ignore backend and unrelated files. If Git reports no changed frontend files, report that there is nothing to review and stop; never fall back to the latest commit or a repository-wide audit. Compare the changed frontend implementation with the relevant token definitions in `token.css` or the repository's equivalent design-system source, inspect only the affected UI when possible, run relevant checks, and return findings without modifying files.
