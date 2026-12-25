# Track 20 dataset and comparison follow-through

Date: 20 December 2026 (Australia/Brisbane). Issue: #227.
Source base: d67809c75f63098746b282b7cbc45c784ffc74ee.

This Ponytail full increment uses TDD and three engineering review roles.
No runtime dependency, reasoner, model call or statistical fit is added.
Other agents retain integration, merging and branch-pruning ownership.
Existing D2/D3, comparators, runners and Track 19 interfaces remain authoritative.
Original studies and PR #289 are unchanged.

## Work packages

| Package | Delivered | Remaining acceptance boundary |
|---|---|---|
| TC03 | HF/primary-source review; exact CC0 CS1 acquisition; 23,120-row grouping/duplicate audit; four complete training families (2,040 rows) structurally admitted for development | Clinical temporal gold, permitted patient/case/source grouping and recipient-availability annotations |
| TC04 | All 72 clock attempts; separate oracle, gold-endpoint relation and document-ingestion analyses | Broader event/linkage discovery and clinical multi-source reconstruction need task-matched references |
| TC05 | Existing frontier handoff retained; bounded document and same-prediction ablations reported separately | Approved no-cost endpoint/configuration and clinical whole-system qualification |
| TC06 | Useful coverage, overclaims, false orders, inconsistencies, family uncertainty/resources; original calibration and negative results retained | Material-error adjudication, correction measurements, explicit source retraction, held-out clinical/risk calibration |

TC01–TC02 remain complete. TC03, TC04 and TC06 are partial; TC05 remains open.
Engineering and public-source admission do not close clinical acceptance gates.

## Data and leakage

The [TC03 receipt](../../evaluation/results/temporal-dataset-admission-20261220/README.md)
binds six files at upstream revision 384ebf53ed5b4c53cc035c5f48d4d4693c06c509.
Direct acquisition failed DNS before receiving bytes; the connector fallback
matched every Git ID and byte size. All 16,980 training and 6,140 test rows remain
in the audit, including 74 and 25 duplicates. No cross-partition family/premise/
input overlap, unresolved mapping, wrong partition or conflicting reference
was found.

The 71 template rows yield 51 active training and 16 active test families.
Inactive rows are legitimate. All four direction/time roles share their original
template-row family. Generation remains shared: template separation does not
establish generator independence. Label inspection does not create an unseen
holdout. Patient, documentation and recipient fields are not manufactured.

THYME notes still require separate agreements; HDC still lacks the selected
case-text/temporal-label bundle. MATRES text rights, TRACIE mirror test-label
provenance and other source-specific holds remain explicit. Public mirrors are
discovery evidence, not blanket permission. No controlled content was acquired.

## Comparison interpretation

The [comparison report](../../evaluation/results/timeline-analysis-20261220/README.md)
reproduces the original comparator fingerprints and keeps estimands apart.
GLiNER recovers 27/29 known clocks with 3/7 unknown overclaims; classical recovers
22/29 with 1/7. Repaired generation has four valid and eight invalid cases; every
unknown slot lies in an invalid case. Zero scored overclaims is not safe abstention.

The authored verifier withholds five unsupported claims and retains four correct
answers. The separate observed neural study has nine failed and five invalid
attempts, leaving no valid learned claim to improve. Neither establishes held-out
clinical benefit. Source-version revision remains supported; explicit retraction
remains unqualified.

MAVEN macro F1 improves while accuracy, Brier, log loss and ECE worsen against
majority. Exact selected document/title/text overlap checks pass; topic and
pretraining independence are unknown. New intervals are post-hoc and retained
beside the original analysis. One-family synthetic intervals remain null.
Track 19's six-page ablation has zero measured downstream loss and does not
justify a larger document model.

## Engineering and receiving

New APIs are tools.temporal_dataset_admission and tools.timeline_analysis.
The reporting recipe consumes frozen observations only. TDD failures include
missing APIs, integer extrema/quantiles and a split-name integration mismatch.
The review panel found and resolved precision issues and examined external
raw-data directory boundaries. Actual acquired/audited raw paths were external.

Result directories retain commands, failures, hashes and gate outcomes. The final
three-role panel binds reviewed sources and reports and discloses same-model agent
correlation. It is not independent clinical review. No reference, acceptance gate,
protocol or dependency pin was weakened. Hosted receiving and integration are
separate from local engineering verification.

Rollback removes this new increment while retaining original studies, source
identities and negative results. No merge, pruning or paid runner is performed
by this lane.

## Published review and final local gate

The reviewed increment is published in [PR #308](https://github.com/edithatogo/rcagent/pull/308).
All three source/evidence roles accept the bounded scope, with findings resolved.
The local reviewed source tree equals the published source tree exactly:
`16bdfc3afcf0eb0b87fbdb82df5757533a2e9680`. The 82 focused tests pass with 98.06%
combined statement/branch coverage across the two new modules.

The complete corrected gate reaches pytest after successful static/governance
and seven deterministic benchmark cases, then terminates at 89% with exit 247.
It collected 7,105 tests and retained 34 visible failure markers in unchanged
files, without final totals or coverage. The [validation receipt](../../evaluation/results/timeline-analysis-20261220/validation/summary.json)
preserves those limits. The PR stays draft; receiving and integration remain
with their existing owners. No global green result or scientific qualification
is inferred from the focused pass or panel agreement.
