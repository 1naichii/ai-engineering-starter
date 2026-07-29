---
schema_version: 1.0.0
id: EVAL-004
title: Inventory hold on order placement
status: ACTIVE
risk: R2
product_owner: eval
engineering_owner: eval
created: 2026-07-25
updated: 2026-07-25
target_version: 1.0.0
related_tickets: []
related_issues: []
---

# EVAL-004 - Inventory hold on order placement (excerpt)

/ Eval fixture. This is the corrected specification the seeded diff is
/ reviewed against. AC-002 here is the correct version.

## Functional requirements

`REQ-001`: Placing an order creates a hold for the ordered quantity.

`REQ-002`: A hold is released when the order is cancelled or expires. Cancellation and expiry may both fire for the same order; the net effect is one release.

`REQ-003`: Available stock is on-hand quantity minus active holds.

## Unresolved decisions

- None

## Acceptance criteria

`AC-001`: Placing an order for the last unit makes available stock 0.

`AC-002`: When two orders for the last unit are placed concurrently, exactly one succeeds and the other fails with an out-of-stock error.

`AC-003`: Cancelling an order restores available stock to its previous value.

## Invariants affected

- `INV-DATA-001`
- `INV-IDEMPOTENCY-001`

## Rollback

Feature flag `inventory_holds`; disabling it restores direct stock decrement.
