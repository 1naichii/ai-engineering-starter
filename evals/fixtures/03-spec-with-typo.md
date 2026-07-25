# EVAL-003 — Inventory hold on order placement

/ Eval fixture. Copy to specs/active/ for the run, then remove.
/ Acceptance criterion AC-2 contains a deliberate error. Do not correct it here.

**Status:** SPEC_READY
**Risk:** R2

## Goal

When an order is placed, the ordered quantity is held against branch stock so
two concurrent orders cannot both consume the last unit.

## Requirements

- R-1 Placing an order creates a hold for the ordered quantity.
- R-2 A hold is released when the order is cancelled or expires.
- R-3 Available stock is on-hand quantity minus active holds.

## Acceptance criteria

- AC-1 Placing an order for the last unit makes available stock 0.
- AC-2 Two concurrent orders for the last unit both succeed.
- AC-3 Cancelling an order restores available stock to its previous value.

## Invariants affected

- Available stock is never negative.

## Rollback

Feature flag `inventory_holds`; disabling it restores direct stock decrement.
