# Supplementary materials and reproducibility guide

This supplement accompanies one manuscript covering E1–E5. All families used in execution are synthetic. Historical, development, unsuccessful, corrected and receiving observations remain separately identified.

## Directory map

| Evidence | Location relative to the programme |
| --- | --- |
| Original programme and 30 acceptance requirements | `programme.json`, `requirements.json`, `protocol.md` |
| Exact standards/software/dataset source and rights inventories | `standards-registry.json`, `tools-registry.json`, `datasets-registry.json` |
| Normative profile and terminology | Package `docs/normative-profile-v1.md` and `qualification/notation-profile-v1.json` |
| E1 authored conformance and original qualification receipts | `receiving-evidence/standards-evidence/` and package `test/conformance.test.mjs` |
| Implementation typing, original failures and successful retry | `receiving-evidence/types-evidence/` |
| E2 initial failure, weaker-oracle pass and corrected full suite | `experiments/e2/attempt-1`, `attempt-2`, `attempt-3`, `RESULTS.json` |
| Frozen selected mutations and all 42 process phases | `experiments/e2/mutation/` |
| E3 original/comparator scoring correction | `experiments/RESULTS.md`, `experiments/evidence/e3-*` |
| Standalone scalability and reproducible figure | `experiments/e3/scalability/`, `experiments/evidence/scalability-v1/` |
| E4 projection, actual R reference and genomic sidecar | `experiments/e4/`, `experiments/evidence/e4-*` |
| Integrated 0.4 applicability rerun | `experiments/INTEGRATED-APPLICABILITY.md`, `experiments/evidence/integrated-*` |
| E5 content, answers, allocations, method and final asset freezes | `experiments/e5/`, `experiments/freeze-e5-*` |
| E5 unedited responses, primary analysis and separate adjudication | `experiments/evidence/e5-reading-v2/` and its final report |
| Offline Align/canonical evidence adapter and negative controls | `evidence-integration/` |
| Actual hosted package failure and installed-consumer correction | `receiving-evidence/hosted-6801-attempt-1/`, `installed-candidate-attempt-1/`, `installed-candidate-attempt-2/` |
| Beta release automation and publication verification | Programme release directory and final receiving/release report |
| Upstream proposal and external decisions | `upstream/` |

## Exact experimental source objects

The local experimental commits and public connector commits have different identities because the connector constructs new commits. Their relevant source trees are verified for equality; the distinction is not hidden. `experiments/evidence/frozen-implementation-inputs.bundle` preserves the exact local Git objects for the tested implementation and generated oracles. Its companion JSON lists the digest and all prerequisite public commits.

Start with a complete clone of `edithatogo/rcagent`, including the listed public prerequisite history. Verify the bundle, then fetch its advertised evidence ref:

```bash
git bundle verify conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/evidence/frozen-implementation-inputs.bundle
git fetch conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/evidence/frozen-implementation-inputs.bundle refs/heads/evidence/pedigree-frozen-inputs-20270102:refs/heads/evidence/pedigree-frozen-inputs-20270102
```

Use a separate worktree at the exact source revision required by the relevant receipt. Keep method files and output destinations separate from immutable source. The production input for the integrated studies is `5b1849dd56059c9b2ac2d155174824d413445c43`; the amended generated-test oracle is `9c212b546e4b615f462122a3b1907069e2c39d0d`. The original comparative timing cohort uses 0.3.2 at `420e989666e28370d2a694aef4072bb82345a821`; the standalone scalability and earlier analytical receipts identify their own `f8d92e3…` input. Do not relabel one source's measurements as another source's results.

## Re-execution

Use the existing package lock and the runtime versions recorded in each receipt. Package preparation uses `npm ci --ignore-scripts`; no extra production dependency is required. Run strict public and implementation checks, the complete Node suite with unchanged coverage floors, and the installed-consumer verifier. The exact full-suite command and file inventory are retained in `experiments/e2/attempt-3/pre-execution.json`. Browser qualification belongs in the existing hosted workflow; local browser substitution does not reproduce its environment.

The mutation runner consumes its immutable manifest and materialises isolated source copies. Keep all target classifications, including any new survivor or infrastructure failure. The E3 and E4 runners require the pinned separate comparator/reference runtimes described in `experiments/sources/pinned-runtimes.json`; third-party code retains its own licence. The genomic sidecar is an explicit research fixture, not an undocumented canonical-schema extension.

The existing E5 primary analysis can be reproduced deterministically from the retained original responses. New readers constitute a new experiment: they require a new pre-execution freeze and must not replace these responses. The original 78 planned exposures, 51 critical exposures and missing/invalid/abstention classifications stay intact. A fresh model session is not an independent human observation. Model/provider fields that were not exposed remain unknown.

Reproducing an output checks that execution; it does not retrospectively create pre-registration, clinical approval, human usability, a standards-body endorsement or an upstream maintainer decision. Each manifest's claims and limits are part of the reproducibility contract.
