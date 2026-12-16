# Cognitive autopsy: fresh local temporal inference

## Authority and ownership

The owner requested continued implementation on 16 December 2026 after PR #278.
Track 12 / issue 116 retains scientific ownership; Track 13 supplies D2/D3 and
process controls. This is a local synthetic research increment, not a clinical
or operational deployment. Existing HDC ethics approval remains in force within
its recorded scope; no new approval is inferred or requested.

Base: `4a75783e07dcca0cce030794386de2d88b5c92e4`.
Branch: `codex/cognitive-autopsy-neural-20261216`.
Date basis: Australia/Brisbane.

The integration lane owns Conductor, the new experiment preparation/execution/
scoring scripts, result receipts and integration. One implementation lane owns
`tools/cognitive_autopsy_generation.py`, its tests and the thin worker wrapper.
The other owns temporary model/runtime acquisition and sanitised setup receipts.
A separate agent checks corpus metadata and reviews the increment; its sole
write is the metadata-only HDC inventory receipt. Only the integration lane
commits or publishes.

## Fit-gap and reuse

The previous increment supplies source-bound D3 pair queries and three-arm
comparison but has no fresh neural observations. The historical timeline
generator has a pinned native Qwen loader, artifact verification, CPU/runtime
checks, offline loading, socket denial, token bounds, memory sampling and raw
output receipts. Its clock-role prompt/parser does not implement this task.

Reuse the unchanged guarded worker with a thin, explicitly identified task
adapter. Reuse `tools.document_run` for frozen single-use process plans and
complete attempt capture. Do not fork the model-loading logic or add a runtime
dependency to the ordinary project environment. The exact checkpoint and
optional runtime remain in a separate temporary workspace.

## Scope and frozen study boundary

- Use the existing 14 authored development scenarios, grouped in one template
  family. Their expected relations were already visible during engineering.
- Feed only D3-visible events, reported clock information, source-bound asserted
  relations and query endpoints to the model. Keep family/reference/outcome
  labels and whole-manifest identity outside producer inputs.
- Freeze the task prompt/parser, tokenizer identities, source hashes, greedy
  decoding, input/output limits and complete process plan before any calls.
- Give each case a fresh conversation. Record planned slots, process invocation,
  generation starts, raw token returns, failures and valid answers separately.
- Replay exact token decoding, then compare rules, supplied neural observations
  and symbolic withholding using the existing comparator. No answer repair,
  result-based case selection, or prompt tuning within the frozen plan.
- Check HDC source inventory using metadata only. A discoverable private backup
  does not by itself admit its case text, annotations or redistribution rights.

Qwen/Qwen3.5-0.8B revision `2fc06364715b967f1860aea9cf38778875588b17`
is the existing candidate, with the historical CPU bfloat16 native profile.
This is task-specific development evidence, not a recommendation or admission
for clinical use, independent-family accuracy, or a consumer target device.
The comparator itself does not authenticate model execution; a separate
source-bound execution receipt supplies that evidence and its limits.

## Validation and rollback

Run meaningful parser, projection and receipt-integrity tests, preflight the
exact frozen inputs, obtain independent agent review and run repository quality
gates without weakening typing, coverage or security controls. Retain negative
acquisition, runtime, process and output evidence. Hosted final-head checks are
separate from local focused checks and study interpretation.

No automatic model or clinical activation is added. Revert this increment to
remove the new task seam while retaining prior source and experiment history.
Do not overwrite any consumed historical plan, worker or result.
