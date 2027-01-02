# Bounded independent review of the current-source mutation replay

## Decision

**Changes required before product execution.** The 14 functional faults and frozen package identities reconcile, but two small harness repairs are needed. No product, mutant, baseline or held-out case was executed by this review.

Preparation commit: `e48d22f7851a20fe36699cf6815962bc2827b2fe`.

Production/test revision: `da2760e8381bcb409c442703941c242c178e1768`.

Freeze SHA-256: `9df52dee1d026cf071c45b7a5d8084558d6683bb7bcc8093f4d50d290deef7f3`.

Reviewed runner SHA-256: `9b36324f8912e6f1a7772b50d5666a40f76c0656a8ebe2b2c36ef8b5bc0a6f13`.

## MCR-01 — error-message and nested-cause labels count as kills

**Material classification finding.** `outcome()` searches every indented `name:` or `code:` line in a selected test's TAP diagnostic. The expression accepts labels inside a YAML block scalar or nested cause. Consequently, a top-level `TypeError` whose message contains `code: ERR_ASSERTION`, or whose nested cause has `name: AssertionError`, is classified as `killed`. The frozen criterion explicitly excludes generic `TypeError` and requires the selected test's actual accepted error class/code.

Twelve explicitly synthetic classifier controls were executed without importing the product. Ten ordinary classifications passed; both misleading nested/text-label controls incorrectly returned `killed` instead of `other_named_failure`. Their exact TAP and process inputs are preserved in `mutation-preexecution-controls.json`. The actual reviewed runner is copied unchanged to `mutation-review-input-runner.py`, so the negative controls remain reproducible after repair. `mutation-classifier-controls.py` replays only these classifier controls.

Minimal correction: accept labels only at the selected test's top-level TAP diagnostic mapping indentation, bounded by its diagnostic delimiters. Do not treat nested mappings, scalar error text, stack text or another test's diagnostics as the selected error class. Preserve all five allowed top-level labels. Add positive top-level assertion/domain-error controls and negative scalar-text/nested-cause controls, then freeze the repaired runner prospectively. No dependency or full YAML framework is necessary for this bounded Node TAP format.

This classifier was inherited from the historical runner. The historical results must remain intact; the finding does not by itself prove any historical mutant was wrongly counted. A result-specific review of the actual selected TAP diagnostics would be needed to revise a historical classification.

## MCR-02 — interrupted receipt updates can erase the last usable state

**Material evidence-retention finding.** `save_json()` directly truncates and rewrites each path. `process()` repeatedly replaces launch intent, observed PID and completion in the same JSON file. A process interruption during a write can therefore leave partial JSON and lose the previously readable state. The new planned denominator is useful, but it does not make these state transitions atomic or ensure raw logs are flushed before a durable completion receipt. This is directly relevant to the programme's actual executor outage and evidence loss.

Minimal correction: implement atomic JSON replacement using a sibling temporary file, file flush/fsync, replace, then parent-directory fsync; flush/fsync raw stdout/stderr before writing their completion hashes. Preserve unresolved partial files where failure prevents replacement. Keep the existing no-overwrite attempt-directory policy, all 14 planned targets, and honest incomplete/unknown status when completion is absent. Test only a small synthetic interrupted-record sequence; do not execute any product mutant to test the recorder.

This repair changes evidence recording, not endpoint thresholds, selected tests, target membership or the 60-second timeout. The new preparation must retain the current failed review and have a new runner/freeze digest before execution.

## Accepted parts of the preparation

All **102 frozen package-file identities** match the specified Git revision. All **14 unique source literals**, corresponding altered-source digests and selected-test file digests reconcile. Comparison with historical runner SHA-256 `40ab9e9789287df2789cdcb25d8664736e81204aef3e0fcfa04e01dccb75072f` confirms **13 unchanged target methods**; M09 changes only the notation implementation variable and selected existing B14 N01 test, preserving its fault meaning. No historical oracle overlay is used.

The 12 original functional targets and two oracle controls remain separately reported, with all setup failures, selection failures, timeouts, abnormal exits, unbuildable changes and survivors retained in the denominator. Passing same-command baselines and syntax checks are required before a kill. Materialization uses the frozen Git source and isolated copies; shared production source is not mutated. There is no install/network step. The narrow conclusion remains hand-selected functional-fault sensitivity, not comprehensive mutation coverage or clinical performance.

The post-repair review can be bounded to the two changed recorder/classifier functions, synthetic controls, the unchanged 14-target mapping and a new prospective freeze. Actual execution still requires the receiving integrator's coordinated serial window.

Reviewer: `/root/standards_research`, agent engineering review. This is a task-specific review, not completion of the programme panel or a human observation.
