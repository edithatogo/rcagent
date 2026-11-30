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

## Corrected supplement and full-source attempt, 30 November 2026

The current caller selects immutable provider
`4057d1a05f862b62abba308c4eced9e0018ac180`. Its existing reusable job still
uses `source_path: tools`; the original blocking registry gate is unchanged.
A separate Linux job uses a fresh, isolated CPython 3.15.2 environment and the
size-, digest- and version-verified OpenGrep 2.0.0 binary to select every
applicable profile over tracked source in `.`. Findings are advisory, while
analysis errors, diagnostics and incomplete rule/target inventories fail.
Only Python has matching tracked targets in this repository.

Both passes use the requested upstream revision and preserve all original
rule bytes, IDs and licence notices. The provider temporarily normalizes
`python_exec_rule-linux-command-wildcard-injection` by moving its existing
selector into the `os` alternative. The original SHA-256 is
`c78b58400f82dfb4b16f6d84549d0a587fc7ee00323159fdbee87e7991deb045`;
the executed derivative is
`1af468e26295af00a2d736207de6550d972f9c031471832772e67cc713f71b5e`.
The earlier receipt above is historical: it predates this correction and the
strict stderr gate, so its counts do not establish corrected selector semantics
or absence of ignored-field diagnostics.

Local executions used unchanged receiving source at
`7d6a8e7c099eb1a20534687bc5281fda2011fd6b`, whose tree matches PR #200 head
`3709f9b788d13609404af57a0b9dbffc5de85286` and includes current master
`f118562b0945b7691cce8130daadbebc2a22acc2`.

| Pass | Observed result | Aggregate receipt SHA-256 |
| --- | --- | --- |
| Corrected tools supplement, OpenGrep 1.33.1 | Passed: 68 rules, 78/78 files, two advisory findings, zero analysis errors or skipped rules/paths. | `9b4886d889daf93373153d90de0a8e81968ee86a416b1d2b8b3b0b8893b7de0f` |
| Full-source Python profile, OpenGrep 2.0.0 | Failed closed: exit 3, eight `PartialParsing` diagnostics and eight skipped-path entries in tests. All 68 IDs and 181 target paths were listed, with 97 unqualified matches; this is not complete analysis. | `0ff30af8ae573b30de78f82afdc49fdce1293a39ac807e578960dd221193b159` |

The full-source diagnostic confirmed unchanged source hashes across execution
and only the two exact permitted engine-option notices on stderr. Source
inventory SHA-256:
`dff3476285b844b2d2fc55b80c21a63568cb1523ca16fab1e0420d88be29e9af`.
Raw reports were temporary and deleted; no source or finding artifacts were
uploaded. No source exclusions, parser projections or policy relaxations were
introduced. Actionlint passed for the updated workflow.

The full-source parser hold and both tools findings remain unresolved. Exact-head
hosted quality results, the required three-role agent panel and receiving
acceptance remain separate gates; agent agreement cannot supply unobserved
execution or accountable authority. Existing offline-security, scientific,
registry-parity and binary-attestation holds retain their owners. This refresh
does not claim a clean scan, complete repository analysis or merged-main status.
Reverting this two-file refresh restores the previous caller, including its
documented historical limitations.
