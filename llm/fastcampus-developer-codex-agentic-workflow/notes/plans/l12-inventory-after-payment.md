# Implementation Plan — Inventory After Payment

## Goal

- Reject an order before saving it or changing stock when any requested product lacks sufficient stock. Validate the whole order before saving: aggregate repeated line items by product, compare every product's requested quantity with its available stock, and reject the entire order if any one product is short. Do not save a partial order and do not change stock for any product in that request. The rejection response status and body are **unresolved** in the policies and need a decision before implementation.
- Keep order creation from deducting stock; deduct each ordered quantity only after successful payment. Observable result: stock is unchanged after order creation and decreases by the ordered quantity after successful payment.
- Preserve failed payments as `payment_failed` orders with their attempt record, without deducting stock. Observable result: payment failure is recorded, `GET /orders/:id` returns 200 with `payment_failed`, and stock remains unchanged.
- Completion evidence for the Issue criteria: `OrderStatus` includes `payment_failed`; failed orders remain queryable and retain their stock; insufficient multi-product orders are rejected without saving or changing any stock; successful payment deducts the ordered quantities; `npm test`, `npm run typecheck`, and `npm run lint` complete successfully. Current code and tests already cover the status, failure preservation, no deduction on failure, no deduction at order creation, and deduction on successful payment. The insufficient-stock-at-order-creation behavior and all three command results remain to be established.

## Files to Change

- File: `src/orders.ts`
  - Approved scope or evidence: Candidate for the Issue criterion requiring insufficient-stock orders to be rejected before saving. Current `POST /orders` validates item shape and product existence, then saves the order without checking stock.
  - Change responsibility: Check aggregate requested quantities for every product before creating or saving the order; reject the whole order if any product is short. Do not partially save the order or mutate stock.
  - Boundary (what this file will not change): Do not deduct stock during order creation or alter payment status, payment-attempt, or payment-time stock behavior. Rejection status and response body are unresolved and must be decided first.

- File: `tests/orders.test.ts`
  - Approved scope or evidence: Candidate test file. Existing tests cover creation without deduction and successful-payment deduction, but do not cover a multi-product order where one product is short.
  - Change responsibility: Add coverage proving that a mixed-availability order is rejected as a whole, no order is persisted, and stock for both sufficient and insufficient products is unchanged; retain coverage for the already tested payment behaviors.
  - Boundary (what this file will not change): Do not encode an assumed rejection status or response body until that policy detail is decided.

## Files to Read First

- File: `labs/CONVENTIONS.md`
  - Why read it first: Establishes repository artifact locations and that lab materials stay unchanged during lab work.
  - Policy, behavior, or evidence it establishes: Plans belong under `notes/`; lab inputs are not implementation artifacts.

- File: `notes/session-handoff.md`
  - Why read it first: Carries forward prior scope, approval boundaries, and unresolved decisions.
  - Policy, behavior, or evidence it establishes: Lab 12 implementation was not authorized by the handoff; prior unresolved decisions must not be inferred from code.

- File: `labs/lecture12/inputs/l12-issue.md`
  - Why read it first: Defines the requested outcome and acceptance criteria for this plan.
  - Policy, behavior, or evidence it establishes: Requires insufficient-stock orders to be rejected before saving, no deduction at order creation, deduction after successful payment, and preservation of failed orders and attempts.

- File: `docs/templates/implementation-plan.md`
  - Why read it first: Defines the required plan sections and prompts.
  - Policy, behavior, or evidence it establishes: The implementation plan structure and the prompts retained in the remaining sections.

- File: `docs/order-policy.md`
  - Why read it first: Sets the order-policy boundary and links order status to payment and inventory policy.
  - Policy, behavior, or evidence it establishes: Status/payment meaning belongs to payment policy; stock availability and quantity changes belong to inventory policy; shortage handling is not inferred from current code.

- File: `docs/payment-policy.md`
  - Why read it first: Covers payment success/failure, attempt history, and order status transitions.
  - Policy, behavior, or evidence it establishes: Failed orders and attempts are preserved; payment-time shortage status and attempt recording remain unresolved; successful payment requires inventory availability.

- File: `docs/inventory-policy.md`
  - Why read it first: Covers stock availability, deduction timing, and shortage behavior.
  - Policy, behavior, or evidence it establishes: Successful-payment deduction and failure non-deduction are recorded; shortage handling and some stock timing details remain unresolved. It does not specify a shortage response for order creation.

- File: `notes/pending-decisions.md`
  - Why read it first: Records the latest human decisions and still-pending policy questions.
  - Policy, behavior, or evidence it establishes: Re-payment conditions and payment-time stock shortage handling are pending; the approved current scope records no known gap for the previously reviewed behavior.

- File: `src/orders.ts`
  - Why read it first: Implements order creation and retrieval.
  - Policy, behavior, or evidence it establishes: Current order creation validates item shape and product existence, saves a `pending` order, and does not check stock or deduct it.

- File: `src/payments.ts`
  - Why read it first: Implements payment failure, payment-time stock validation, and successful-payment deduction.
  - Policy, behavior, or evidence it establishes: Current code aggregates repeated order lines by product for payment-time availability, checks stock before successful payment, records failure without deduction, and deducts stock on success. Its existing shortage response is observed behavior, not approved policy.

- File: `src/store.ts`
  - Why read it first: Defines order status, product/order storage, and payment-attempt storage.
  - Policy, behavior, or evidence it establishes: `payment_failed` is already part of `OrderStatus`; products and orders use maps and attempts use an array.

- File: `src/admin.ts`
  - Why read it first: Implements administrator order-list fields.
  - Policy, behavior, or evidence it establishes: Current `payment_failed` orders can include latest failed-attempt amount and timestamp; this is separate from order-creation stock validation.

- File: `tests/orders.test.ts`
  - Why read it first: Shows existing observable behavior and test gaps.
  - Policy, behavior, or evidence it establishes: Tests cover creation without deduction, successful-payment deduction, failed-order retrieval and no deduction, and admin failure details; they do not test a multi-product order rejected before persistence when one product is short.

- File: `package.json`
  - Why read it first: Identifies available verification commands.
  - Policy, behavior, or evidence it establishes: Defines `test`, `typecheck`, and `lint` scripts; definitions do not establish that they pass.

## Steps

Repeat this block for each ordered step:

### Step [number]: [short action]

- Input evidence:
- Allowed change:
- Observable end state:
- How to check:

## Tests to Add or Update

For each Steps item, add a test block linked to its observable end state. If a step needs no test, record that and why:

- Step and end state:
- Verification target:
- Test or command to run:
- Expected evidence:
- Not applicable (if no test) and reason:

## Risks

For each identified risk, fill in:

- Risk and supporting evidence:
- Possible impact:
- How the risk will be detected:

## Out of Scope

List work excluded from this plan, by category where applicable:

- Files or artifacts:
- Behaviors:
- Policies or decisions:

## Stop Conditions

### Approval Gate

- Before this implementation plan is approved, do not modify files under `src/` or `tests/`.
- Approval status (pending/approved/rejected), approver, and approval basis or record:

### Stop Criteria

Fill in each condition with its observable trigger and next action:

- Success: [evidence that the Goal and every Step end state and applicable test criterion are satisfied]
- Iteration limit: [numeric maximum attempts or cycles] / [action when reached]
- Stagnation: [observable signal and threshold for no progress] / [action when reached]
- Human judgment: [decision or conflict requiring a person] / [who must decide and what is needed]
