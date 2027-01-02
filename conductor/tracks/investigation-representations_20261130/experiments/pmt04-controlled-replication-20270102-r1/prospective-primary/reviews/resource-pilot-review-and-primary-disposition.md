# PM-T04 actual pilot audit and primary-scope disposition

## Decision

**The ten-slot development pilot reconciles successfully. The unchanged v3 instruments and 110-slot plan are accepted for the separate primary phase**, subject to the prospective configuration, independently retrieved remote-freeze receipt, storage guards and receiving integrator's explicit execution window. This review is not itself the remote freeze or a start instruction.

The study remains `PM-T04-controlled-replication-20270102-r1`, targeting exact source `2cb726ef8a58882d651c032b64a408ca42aab49c`. The five reviewed instrument digests are unchanged from the accepted v3 pilot review. No fixture, sampling order, analysis rule, tolerance, timing/RSS budget or timeout was altered after the pilot. The primary plan still contains **90 rendering slots and 20 boundary controls**, with all 110 retained regardless of outcome.

## Actual pilot evidence

Pilot configuration SHA-256: `009de150a83e6461fde219009ca3162c15242d31efa4d2a730575dac4764f654`.

The configuration was frozen at `2027-01-02T09:33:15.671973+00:00`, after the accepted pilot review and before actual execution at `09:33:15.871Z`. The run finished at `09:33:24.713Z`. The retained receiving-integrator instruction allocated this window and deferred other heavy pedigree work; complete host isolation is not established.

All **10 planned slots** have launch intent, confirmed child PID, matching child/parent receipts, successful process termination, complete pipeline timing, positive RSS and all required invariant outcomes. There were **zero observed budget breaches, missing pipeline/RSS observations, timeouts or signals**. The largest saved full-pipeline time is **799.498514 ms**, and the largest full-process maxRSS is **88,100 KiB**. These are retained observations from the five strata at 18 people on each of the two API paths, not remeasured values or evidence about 200-person behavior.

The original budgets remain **29,763 ms / 111,616 KiB**, with **30,000 ms** per-child timeout. They are research criteria, not service guarantees. Full-process RSS includes imports, setup, postchecks and flushed SVG output, before final receipt serialization. The auxiliary pipeline-end RSS is a cumulative high-water mark. Canonical and native pipelines perform different work; the measurements do not establish a direct speed ranking.

## Independent verification actually performed

The reviewer ran a read-only audit, exit 0, approximately 0.65 seconds. No product rendering or measurement was repeated. It verified:

- **92 source files** against the exact recovered-source manifest and **968 Mermaid/core peer-package files** against their recorded dependency manifest. The saved execution-time source/dependency before-and-after records are equal; the independently read current files still match those manifests.
- **13 pilot summary/evidence manifest entries**, **71 individual raw files** and byte equality of every corresponding ZIP entry, plus the archived configuration and raw manifest.
- Exact reviewed instrument, review, source, configuration and ordered-slot bindings, including prospective review/freeze/execution ordering.
- Every child's lifecycle timestamps, process identifiers, successful exit, full-pipeline completion, RSS/timing budgets, required named invariant checks and actual input/output hashes.
- The saved SVGs' canonical metadata, all person and parentage identities, positive finite view bounds and actual source-unit counts, independently from the recorded boolean outcomes. Native receipts contain positive measurer-call counts.

The retained analyser's result and the independent audit agree. Result SHA-256: `dab8b0120e278e76066dbc2b07debcbc4bacaedc58c1b5c5dd4fe119d7b9098f`. The 148,231-byte raw ZIP has SHA-256 `6d4dc733059027acc58a1fbe043c9bef4978cc1d9692667aa8cdc8e5a5be91e6`.

## Primary gates and unchanged interpretation

Prepare a new timestamped primary configuration binding the exact source/peer manifests, the existing v3 instrument digests, the full registered 110-slot order, this primary-scope review, the actual pilot evidence and the integrator's next execution-window instruction. Persist it remotely and independently retrieve/verify it before execution. The runner must enforce the actual remote receipt's configuration/source/repository/commit/time identity and the fixed storage reserves. No primary slot has been examined by this review.

Use a fresh persistent attempt directory, one fresh process per slot, and retain every process failure and incomplete observation. A negative research envelope is a study result, not permission to increase a limit or repeat selected cases. Any additional instrument change requires a new identified preparation/review; it cannot silently inherit this approval.

The original reported 110-attempt primary, its **18 reported RSS breaches and one unmeasured SIGKILL**, and the loss of original raw evidence remain visible and separate. This pilot and subsequent controlled primary cannot recover, replace or pool those observations. A passing small pilot does not resolve the original negative resource finding.

This exact-source replication also does not automatically qualify the combined current receiving package: its analytical/conformance/interchange source and import graph differ from source `2cb`. A release-readiness decision must retain that applicability limit. No browser-font, physical printing, human usability, clinical accuracy, independent human sample or population claim follows from this audit.

Own evidence: `resource-pilot-independent-audit.py`, `resource-pilot-independent-audit.json`, and `resource-pilot-audit-execution.json`. Reviewer `/root/standards_research`; task-specific agent engineering review, not final programme-panel or clinical acceptance.
