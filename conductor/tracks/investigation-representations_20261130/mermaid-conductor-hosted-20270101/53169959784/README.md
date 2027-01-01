# Hosted manual Carepath production qualification

The pinned Mermaid monorepo source `fbf5bb7e94403a41544007d426d05703c801f4db` qualifies **36 of 39 installed-profile tasks** in the original 42-task plan. The four requested implementation tasks (T02-09, T02-10, T02-11 and T03-09) and their grammar/rendering qualification tasks (T02-12 and T03-10) pass. The [source-bound hosted evidence](runner-evidence/acceptance.json) records 163 harness tests with actual Chromium, 294 Carepath tests, 82 Python tests and 9 Node provenance tests, plus successful build/types, lint and upstream units. Production grammar and rendering are qualified within the documented manual Carepath scope. Provider invocation and provider-driven production-diagram acceptance remain false: T04-07–09 remain open, and T04-10–12 apply only to the overlay.

The [production checkpoint](../../mermaid-conductor-production-20270101.md) records the current instruction and exact evidence. Fresh local installation and current-head hosted receiving remain pending. Earlier workspace checkpoints and the separate BPMN, pedigree and provider lanes are preserved.

Original-byte reports and all 36 receipts are retained. Log envelopes preserve original UTF-8 bytes reversibly. The origin inventory covers every ZIP member and states which members were selected.

The original runtime context slice is retained at `workspace-evidence/conductor/tracks/context_smoke/context-slice.json`; its SHA-256 matches the original T01-06 output checksum. No historical slice was substituted.
