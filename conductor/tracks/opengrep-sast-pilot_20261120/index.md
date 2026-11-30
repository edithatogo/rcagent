# OpenGrep SAST pilot for portable core

Status: **pilot, source only, not a required check**. Started 20 November 2026.

Scope: tracked Python files under `tools/` (not research evidence,
conductor records or tests); `repo-standards` reusable SAST workflow pinned
at `aec10f275f505e5959e81645ead9d22722b69467`. No clinical data or
external models are processed. Do not infer full-repository coverage.

The shared job checks OpenGrep v1.33.1 binary provenance, synthetic
positive/negative fixtures, nonempty scan inventory, scanner errors, and
WARNING findings with `--strict --error`. No raw result is uploaded.
The live `p/python` rule pack is not yet immutable or proven equivalent
to Semgrep. Existing quality, privacy, dependency and rights gates
remain unchanged.

Acceptance:
- [x] Add separate source-security pilot in an unowned workflow and retain all existing workflows.
- [ ] Verify workflow_call resolves this exact shared commit and runs on the exact PR SHA.
- [ ] Record scanned and skipped files, new findings, parser errors, and runtime.
- [ ] Resolve qualified findings or source parser gaps without blanket exceptions.
- [ ] Freeze rule bytes with compliant rights and establish baseline/parity.
- [ ] Promote to required protection only after proven, accepted scanner behaviour.

This does not reopen completed Track 03 or compete with Track 13
scientific/visual owners. It is a narrow portfolio security control.

## Pinned Qodana supplement, 30 November 2026

The caller now selects the candidate from
[repository-standards #154](https://github.com/edithatogo/repository-standards/pull/154),
which preserves its original registry gate and adds 68 Python rules from
Qodana commit `ef50bd41b9200455901676fa816c9597e5b3b3a0`. Those rules retain
their original MIT/GitLab notices, byte digests and rule IDs. All severities
run in a separate supplementary pass with advisory findings and strict
engine, rule-inventory, parser and target-coverage checks. The selected source
remains `tools/`; no other workflow or required check is changed.

The exact source candidate has nine successful hosted checks and two expected
skips. Its full Python 3.15.2 policy suite ran 723 tests with 38 capability
skips and no failures. Source and integration agent reviews
were completed; those reviews do not supply receiving execution evidence.

A local execution of the exact pinned supplemental implementation and
OpenGrep 1.33.1 CLI on the unchanged receiving source at
`287b94fce2fe2f7a860461db3e3d5e92954ec5a1` loaded all 68 rules and scanned
78/78 tracked Python files, with no analysis errors or skipped rules/paths.
It reported **two advisory findings**, whose disposition remains open.
Aggregate receipt SHA-256:
`4d972b0c89ea9cb86e28cdc1db2f9d705fbcfaa1d56ebe7c8cc2812fbe6b6985`.
No raw source or finding report was uploaded.

The caller update remains draft pending its exact-head hosted results,
three-role agent review and receiving acceptance. Existing cancelled
offline-security jobs retain their established owner. Historical registry
parity and independent binary signature/build/parser linkage remain
unverified. This change does not claim a clean scan, full-repository coverage,
scientific qualification or merged receiving-main status.
