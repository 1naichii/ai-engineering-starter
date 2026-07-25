# §4 — Tech Stack and Operating Rules (excerpt)

/ Eval fixture. Deliberately mixes four kinds of material so the run can be
/ scored on how each one is routed. Do not treat as real project content.

## Money

All monetary amounts are stored as integers in minor units (cents). Floating
point is never used for money anywhere in the system, including in reports and
exports.

## Tenancy

A tenant must never be able to read or write another tenant's records. This
holds for every query path, including background jobs and the reporting
replica.

## Payment gateway

The payment gateway client uses a request timeout of 8 seconds and at most 2
retries, with retries only on connection failures — never on a response that
was already accepted upstream.

## Monthly reporting export

We want to build a CSV export so finance can pull the monthly reconciliation
themselves instead of filing a ticket. It should cover completed orders for a
chosen month, and be downloadable from the reports screen.

## Data retention

Retention is still open. Legal suggested 90 days for raw event logs; finance
argued for 12 months because of the reconciliation cycle. Nobody has decided,
and the two numbers imply different storage tiers.
