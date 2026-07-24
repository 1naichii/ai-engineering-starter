# §9 — Folder Structure

[← §8 Access Control](08-access-control.md) · [§10 Roadmap →](10-roadmap.md)

Repository/module layout and the boundaries that make later extraction cheap.

## Layout

```text
[repo-root]/
  [app or packages]/
    [module]/        # [responsibility]
    [module]/        # [responsibility]
  [shared]/          # [reused across surfaces]
```

## Boundaries

- [Which modules are independently extractable and why the seam is placed there.]
- [What is shared (types, clients, stores) and what is surface-specific.]
