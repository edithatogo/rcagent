# Architecture Decision Records

Architecture Decision Records explain durable technical choices that affect multiple tracks or future maintainers.

## Principles

- Prefer maintained frameworks behind thin project contracts.
- Record exact alternatives, evidence, device and privacy constraints, maintenance burden, and removal path.
- Experimental adoption is not a permanent decision.
- An ADR does not override an owner decision gate or product safeguard.

## Naming

`NNNN-short-title.md`

Use [template.md](./template.md). Accepted ADRs must link validation and rollback evidence.

## Current research decisions

- [0013 — Selective Rust evidence core](./0013-selective-rust-evidence-core.md): retain Python while measuring a bounded Rust core/worker spike. A whole-repository migration is not selected.
- [Spirometry evidence adapter](../../docs/adr/spirometry-adapter.md): an
  owner-requested ADR at the specified docs path, with optional deterministic
  extraction and evidence-aware quality checks; synthetic engineering only.

- [CXR evidence adapter](../../docs/adr/cxr-evidence-adapter.md): optional synthetic-only receipt, privacy admission and visual inspection contract; no model or clinical qualification. The ADR was committed before implementation.

- [Synthetic CTG evidence adapter](../../docs/adr/ctg-evidence-adapter.md): optional PNG digitisation and source/clock/annotation contracts; model execution and clinical qualification remain unavailable.
