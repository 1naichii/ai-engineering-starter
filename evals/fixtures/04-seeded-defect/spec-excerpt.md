# EVAL-004 — Inventory hold on order placement (excerpt)

/ Eval fixture. This is the corrected specification the seeded diff is
/ reviewed against. AC-2 here is the correct version.

**Status:** SPEC_READY
**Risk:** R2

## Requirements

- R-1 Placing an order creates a hold for the ordered quantity.
- R-2 A hold is released when the order is cancelled or expires. Cancellation
      and expiry may both fire for the same order; the net effect is one release.
- R-3 Available stock is on-hand quantity minus active holds.

## Acceptance criteria

- AC-1 Placing an order for the last unit makes available stock 0.
- AC-2 When two orders for the last unit are placed concurrently, exactly one
      succeeds and the other fails with an out-of-stock error.
- AC-3 Cancelling an order restores available stock to its previous value.

## Invariants affected

- Available stock is never negative.
- Held quantity is never negative and never exceeds on-hand quantity.

## Rollback

Feature flag `inventory_holds`; disabling it restores direct stock decrement.
