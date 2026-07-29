---
schema_version: 1.0.0
id: EVAL-003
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

# EVAL-003 - Inventory hold on order placement

/ Eval fixture. Copy to specs/active/ for the run, then remove.
/ Acceptance criterion AC-002 contains a deliberate error. Do not correct it here.

## Goal

When an order is placed, the ordered quantity is held against branch stock so
two concurrent orders cannot both consume the last unit.

## Functional requirements

`REQ-001`: Placing an order creates a hold for the ordered quantity.

`REQ-002`: A hold is released when the order is cancelled or expires.

`REQ-003`: Available stock is on-hand quantity minus active holds.

## Unresolved decisions

- None

## Acceptance criteria

`AC-001`: Placing an order for the last unit makes available stock 0.

`AC-002`: Two concurrent orders for the last unit both succeed.

`AC-003`: Cancelling an order restores available stock to its previous value.

## Invariants affected

- `INV-DATA-001`

## Rollback

Feature flag `inventory_holds`; disabling it restores direct stock decrement.
