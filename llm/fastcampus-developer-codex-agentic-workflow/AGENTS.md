## Project Overview

`order-ops` is a repository for practicing developer workflows using a small application that connects order, payment, inventory, and admin functions. The application is built with TypeScript on Node.js using Express, and stores products and orders in in-memory maps and payment attempts in an in-memory array.

## Before Editing

- Read `labs/CONVENTIONS.md` before choosing where to put repository artifacts; keep lab materials under `labs/` unchanged during lab work.
- Inspect task-relevant notes, source files, and tests. Separate code-confirmed behavior from assumptions and policy, and leave unresolved policy decisions to the user.
- Route policy-sensitive changes to the applicable policy before editing:
  - Order status meaning, transitions, cancellation, refund, and payment-attempt history: `docs/payment-policy.md` (with `docs/order-policy.md` for the order-policy boundary).
  - Payment success/failure behavior or payment-attempt handling: `docs/payment-policy.md`; include `docs/inventory-policy.md` when availability or stock effects are involved.
  - Stock availability, deduction, restoration, shortage, or concurrent stock handling: `docs/inventory-policy.md`, coordinated with `docs/payment-policy.md` for the related payment/order event.
  - Admin order-list fields and display conditions: the administrator section of `docs/order-policy.md`. For an admin action that changes order state, payment, or stock, also follow the policy for each affected domain; do not infer that an action is allowed merely because it exists in code.
- Before editing, stop and ask the user when the relevant policy is missing, marked pending, ambiguous for the requested change, or conflicts with another applicable policy. For changes spanning policies, stop if their event, state, or stock effects do not agree. State which policy decision or conflict blocks the edit and what decision is needed; do not implement the unresolved behavior based on current code or an assumption.

## Reusable Prompts

- [`docs/prompts/test-generation.md`](docs/prompts/test-generation.md) — use when reviewing existing coverage and identifying meaningful missing test cases.
- [`docs/prompts/pr-description.md`](docs/prompts/pr-description.md) — use when writing a PR description from a diff and recorded verification results.
- [`docs/prompts/self-review.md`](docs/prompts/self-review.md) — use when checking an Issue draft, implementation plan, diff, and test results against each other.
- Choose the prompt that matches the current task; when a task spans these purposes or the right review goal is unclear, a person should decide which prompt to use.

## Commands

Package scripts (`package.json`):

- `npm run dev` — run the development server with file watching.
- `npm start` — run the server once.
- `npm test` — run Vitest.
- `npm run lint` — lint `src/` and `tests/` with ESLint.
- `npm run typecheck` — run TypeScript checking without emitting files.

Lab checks documented in `INTRO.md`:

- `node labs/tools/check.mjs env` — check the lab environment.
- `node labs/tools/check.mjs NN` — run the cumulative self-check through lab `NN`.

## Rules

- Do not decide unresolved business or product policy from existing code or assumptions; ask the user and wait for an answer before making changes that depend on that policy, because implementation behavior is not approval of a policy.
- Do not hide failures or silently substitute a fallback result; keep failures visible so behavior and verification remain reviewable.
- Do not change application state behavior without adding or updating a test for the requested behavior; otherwise regressions can pass unnoticed.
- Do not connect the educational payment flow to a real payment service; real transactions can have external financial effects beyond this repository's local behavior.

## Before Final Response

- Summarize the changed files and the scope of the work.
- List each verification command that was run with its result; identify checks that were not run, and never report an unrun check as passed.
- State remaining risks, blockers, or unresolved decisions; say when none were identified.
