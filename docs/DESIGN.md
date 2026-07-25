# Design

The UI/UX source of truth. Replace every bracketed field before the first
user-facing feature enters `SPEC_READY`.

A specification describes *what* a feature must do; this document describes what
it must look and feel like, and which of those choices are binding. When a
specification's `UI/UX impact` section deviates from anything here, the deviation
is an unresolved decision until a human approves it — not an implementer's call.

## Design principles

1. [Principle, stated so it can settle an argument. "Density over whitespace: this is a working tool, not a landing page."]
2. [Principle]
3. [Principle]

## Voice and tone

| Surface | Tone | Example | Avoid |
|---|---|---|---|
| [Empty states] | [Tone] | [Copy] | [Anti-pattern] |
| [Error messages] | [Tone] | [Copy] | [Anti-pattern] |
| [Destructive confirmations] | [Tone] | [Copy] | [Anti-pattern] |

## Layout and grid

- Grid: [columns, gutter, max content width]
- Spacing scale: [e.g. 4 / 8 / 12 / 16 / 24 / 32 / 48]
- Page shell: [navigation, header, sidebar behavior]

## Component inventory

Every component a specification may reference by name. A feature that needs a
component not listed here is proposing a new one, which is a design decision.

| Component | Purpose | Variants | Owner file |
|---|---|---|---|
| [Button] | [Primary action] | [primary / secondary / destructive / disabled] | [path] |
| [Component] | [Purpose] | [Variants] | [path] |

## State matrix

Every data-bearing view must define all of these. An undefined state is the most
common source of a UI defect that no acceptance criterion catches.

| State | Requirement |
|---|---|
| Empty (first use) | [What the user sees and the one action offered] |
| Empty (filtered to nothing) | [Distinct from first use — say so] |
| Loading (initial) | [Skeleton / spinner / progressive, and after how long] |
| Loading (refresh of existing data) | [Whether stale data stays visible] |
| Partial | [Some sources failed: what renders, what is marked degraded] |
| Error (recoverable) | [Message, retry affordance, what is preserved] |
| Error (terminal) | [Message, escape route, support reference] |
| Success | [Confirmation, and whether it is transient] |
| Offline / stale | [What is readable, what is blocked, how it is signalled] |

## Interaction and motion

- Feedback latency budget: [action acknowledged within Xms; spinner only after Yms]
- Optimistic updates: [where allowed, and how a rollback is shown]
- Motion: [durations, easing, and what respects `prefers-reduced-motion`]
- Destructive actions: [confirmation pattern, undo window]

## Responsive behavior

| Breakpoint | Width | Layout change |
|---|---|---|
| [Mobile] | [< 640px] | [Change] |
| [Tablet] | [640–1024px] | [Change] |
| [Desktop] | [> 1024px] | [Change] |

## Accessibility

Binding, not aspirational. These are testable and belong in acceptance criteria.

- Conformance target: [e.g. WCAG 2.2 AA]
- Contrast: [minimum ratios for text and non-text]
- Keyboard: [every interactive element reachable; visible focus; no traps; documented shortcuts]
- Focus management: [where focus moves on dialog open/close, route change, async completion]
- Screen readers: [landmark structure, live-region policy for async results, label requirements]
- Motion and timing: [reduced-motion behavior; no timeout shorter than X without extension]

## Internationalization and copy

- Locales: [supported set, default, fallback]
- Text expansion allowance: [e.g. layouts survive +40%]
- Formatting: [dates, numbers, currency, time zone rule]
- Direction: [LTR only / RTL supported]

## Design tokens

The names implementations must use. A raw hex or pixel value in a diff, where a
token exists, is a correctness finding.

| Token | Value | Used for |
|---|---|---|
| [color.surface.default] | [value] | [Usage] |
| [color.text.muted] | [value] | [Usage] |
| [space.md] | [value] | [Usage] |
| [radius.control] | [value] | [Usage] |

## External references

| Artifact | Location | Authority |
|---|---|---|
| [Design file] | [Link] | [Binding / illustrative] |
| [Prototype] | [Link] | [Binding / illustrative] |

A link is not a source of truth. Anything binding is transcribed into this
document; a design file that changes without a change here has not changed the
contract.

## Unresolved decisions

- None
