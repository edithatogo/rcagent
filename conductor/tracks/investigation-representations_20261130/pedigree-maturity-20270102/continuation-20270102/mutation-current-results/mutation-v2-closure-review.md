# MCR-01 and MCR-02 closure: current mutation replay v2

**Accepted for the frozen 14-target serial functional replay.** Both material pre-execution findings are closed in preparation commit `d9258dec2220e18f795dbbfdacc2305b133a2cc2`. This does not report an observed mutation score: no product baseline, mutant or held-out test was executed by this reviewer.

The revised runner SHA-256 is `dd6132ae4cd9e6257caf6dfa5da760eb6384f0db20e9b8a0e095b0c61156e243`; freeze SHA-256 is `604c4c6115ea2e76ca0b2e1e0221f8a94863095bf2cdb23fc9b553f3cdf488d8`. The frozen package/test revision remains `da2760e8381bcb409c442703941c242c178e1768`. Comparing the complete v1 and v2 freeze JSON shows only the freeze timestamp and runner digest changed. All 102 inventory entries, 14 targets, selected tests, source replacements, expected counts, 12+2 reporting and 60-second process timeout are unchanged.

## MCR-01: classification

The revised `outcome()` bounds examination by the selected TAP diagnostic's opening and closing markers and accepts only `name`/`code` fields at the mapping's exact top-level indentation. Nested causes, block-scalar error content and stacks cannot contribute accepted labels. All five allowed top-level error labels remain accepted.

The reviewer independently executed the retained **12 synthetic classifier controls** against v2: **12 passed**, including the two previously failing TypeError/nested-label cases. The original negative review, exact old runner and controls remain unchanged.

A separate read-only audit of the **14 actual historical mutant TAP outputs** found that every retained historical kill has an accepted top-level label and matching receipt hash: 13 assertion errors and one `PedigreeInterchangeError`. Thus this newly exposed classifier weakness does not alter those specific historical classifications. That audit does not re-execute the historical study or broaden its selected-fault coverage claim.

## MCR-02: recording

`save_json()` now writes to a unique sibling partial file, flushes and fsyncs it, atomically replaces the destination, and fsyncs the parent directory. `process()` flushes and fsyncs stdout/stderr before calculating their completion hashes.

The reviewer independently exercised a synthetic recorder interruption by making only atomic replacement fail. The previous PID receipt remained byte-identical and readable, the newly written partial file was preserved, and a subsequent successful update produced a readable completion receipt. A tiny Python child emitting a clearly labelled development string then completed through the same recorder; its PID, completion status and raw stdout/stderr hashes reconciled. No product code was invoked. These checks establish the intended update behavior, not a guarantee against loss of the storage device itself.

## Execution and evidence boundaries

Proceed only with the exact reviewed v2 freeze in a new persistent attempt directory during the integrator's coordinated serial window. Retain all 14 planned targets and all failures, surviving mutants, timeouts and incomplete attempts. The passing baseline and exact named-test error criteria remain required. Results on this public source must remain separate from the earlier source/oracle cohort. The revised amendment retains the original preparation's creation timestamp; the actual v2 prospective identity is the new freeze timestamp/digest and preparation commit.

Evidence: `mutation-v2-closure-controls.json`, the retained `mutation-recorder-control-v2/` files, and `historical-mutation-label-audit.json`. Reviewer `/root/standards_research`; task-specific agent engineering review, not human or clinical assessment and not final programme-panel acceptance.
