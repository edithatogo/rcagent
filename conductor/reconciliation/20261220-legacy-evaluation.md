# Legacy evaluation reconciliation into Tracks 05, 12 and 20

**Inspected revision:** `d67809c75f63098746b282b7cbc45c784ffc74ee`.
**Date basis:** 20 December 2026, Australia/Brisbane.
**Scope:** evidence reconciliation, a read-only migration adapter, tests and review.
Formal archival, integration and merging remain with the receiving agents.

## Decision

Preserve the historical programme as incomplete research history. Consolidate
its reusable methods and unresolved questions into the existing canonical
owners. No H0–H8 model comparison is restarted, no old score is admitted, and no
historical clinical text becomes a synthetic benchmark fixture.

The [source inventory](../../evaluation/results/legacy-evaluation-reconciliation-20261220/source-inventory.json)
records all **186 retained blobs** in the named historical scope at the inspected
Git tree, including empty scaffolds, with path, byte count and Git blob identity.
It is a source inventory, not proof of source fidelity, rights, execution or
off-repository custody. The [adapter](../../tools/legacy_evaluation.py) generates
a separate current-working-tree availability/SHA-256 report and lossless
H0/H1 CSV crosswalk. [Review and validation](../../evaluation/results/legacy-evaluation-reconciliation-20261220/README.md)
record what actually ran.

## Evidence classes and observed inventory

| Evidence class | Observed at the inspected revision | Interpretation |
| --- | --- | --- |
| Planned H0–H8 slots | 225: H0–H7 each 9 cases × 3 repeats; H8 9 × 1 | Design denominator, never an execution count |
| Retained condition files | Four non-empty Markdown templates and 24 empty `.gitkeep` files | No accessible complete execution package for any canonical slot |
| H0/H1 historical CSV | 55 rows: H0 28, H1 27; all `not-admitted`; one reported H1 error | Dated audit assertions, with reported sizes and missing fields preserved |
| Current files referenced by that CSV | One retained H0 `case-01/run-1` template; 54 paths absent | The retained row is outside the planned NZ/AU case keys; matching size does not admit it |
| Case collection | Seven NZ HDC derivatives; zero AU case files | Historical real-case derivatives, not synthetic data or a source-rights clearance |
| Primary scores and blinding | Zero non-comment score rows and zero blinding-map entries | No admitted scoring cohort or observed agreement |
| Pilot calibration | Unfinished tasks and blank rubric calibration log | Protocol exists; empirical calibration is unsubstantiated |
| Separate prospective study | Retained projection records one incomplete-generation failure and one unattempted slot; 0/2 admitted | Actual recorded negative outcome of a different consumed study, with private raw custody not freshly inspected |

Sources: [Phase 4 manifest](../../evaluation/analysis/phase4-canonical-run-manifest.md),
[historical CSV](../../evaluation/analysis/h0-h1-run-manifest.csv),
[August inventory](../../evaluation/analysis/phase4-manifest-audit-receipt.md),
[dataset index](../../evaluation/datasets/README.md),
[primary score schema](../../evaluation/analysis/rubric-scores.csv),
[blinding map](../../evaluation/results/blinding-map.csv), and
[prospective capture receipt](../tracks/eval-blocker-remediation_20260803/prospective-capture-20260831.md).

“Unavailable in this revision” does not mean an experiment never happened.
The repository cannot currently establish the historical execution claims.
No private store, external operator history or untracked local archive was
searched. No unavailable raw content is reconstructed from a normalised answer.

## Per-condition reconciliation

Every condition has retained specification, plan, metadata and index under
`conductor/tracks/eval-run-HN_20260225/`. All nine metadata files still say
`new`; those labels neither prove nor disprove execution. The following
reported inventories come from the August audit and remain separate from the
four currently retained templates.

| Historical track | Intended condition | Historical receipt assertions | Current evidence and unresolved gap | Recommendation and canonical home |
| --- | --- | --- | --- | --- |
| [H0](../tracks/eval-run-H0_20260225/index.md) | Raw API control without skill | 28 raw and 28 normalised; one extra path; incomplete metadata | Three `case-01/run-1` templates; no canonical source/run package; model/runtime/prompt/cost/timing provenance absent | Supersede execution orchestration as incomplete history; preserve raw-control contrast under CAW04–07 and TC04 |
| [H1](../tracks/eval-run-H1_20260225/index.md) | Claude Code Sonnet | 27 raw/27 normalised; CSV reports one error and incomplete metadata | Three empty scaffolds; all 27 CSV paths absent | Preserve the reported error and missingness; future matched condition belongs to CAW21/TC04–05 |
| [H2](../tracks/eval-run-H2_20260225/index.md) | Claude Code Opus | 27 normalised, no raw | Three empty scaffolds; no execution provenance or derivation chain | Supersede incomplete plan; recover original evidence only if scientifically useful |
| [H3](../tracks/eval-run-H3_20260225/index.md) | Gemini CLI | 27 normalised, no raw | Three empty scaffolds; same provenance gap | Supersede incomplete plan; canonical local/frontier contrast needs a new freeze |
| [H4](../tracks/eval-run-H4_20260225/index.md) | Codex CLI / GPT-4o | 29 raw across `H4` and `H4-codex-cli`; 27 normalised | Three canonical scaffolds; reported cross-tree joins unverified | Preserve both reported identities; no automatic join or product-version substitution |
| [H5](../tracks/eval-run-H5_20260225/index.md) | Qwen CLI | 29 raw across `H5` and `H5-qwen`; 27 normalised | Three scaffolds; reported joins and operator evidence unavailable | Supersede orchestration; preserve Qwen CLI versus later local-runtime identities |
| [H6](../tracks/eval-run-H6_20260225/index.md) | Kilo Code | Two raw, 54 normalised across OpenCode/Kilo; 25 empty | Three Kilo scaffolds; alternate harness equivalence unproven | Preserve alternate trees and empty-output negatives; do not merge conditions |
| [H7](../tracks/eval-run-H7_20260225/index.md) | GitHub Copilot | Two raw, 54 normalised across Amp/Copilot; 27 empty | Three Copilot scaffolds; harness/provenance ambiguity unresolved | Supersede incomplete plan; no automatic Amp-to-Copilot relabelling |
| [H8](../tracks/eval-run-H8_20260225/index.md) | Human expert | One raw, 27 normalised against nine planned human slots | One unfilled `case-01` template and one scaffold; no verified human response or attestation | Genuine human-comparator research remains outstanding if required by a new question; H8P cannot fill it |

The historical audit separately reports H8P panel trees (27 raw/27 normalised)
and H9/H10 (four raw). None is currently retained in the inspected tree.
They remain out of the 225-slot design. Repository agent review and H8P output
are never H8 human observations.

### Historical inventory arithmetic conflict

The August audit's H0–H8 table sums to **118 raw and 298 normalised files**.
Its prose instead reports **149 and 325**. The differences, 31 raw and 27
normalised, equal the separately excluded H8P plus H9/H10 counts. This arithmetic
suggests mixed scope in the prose total; it does not prove the original collection
method. Preserve both assertions and the original receipt. Neither total is a
fresh inventory or an eligible-slot count.

## Supporting historical tracks

| Track | Actual material and reusable work | Unresolved or inadmissible evidence | Recommended disposition |
| --- | --- | --- | --- |
| [Protocol](../archive/eval-protocol_20260225/index.md) | Five protocol documents; anchored D1–D8 rubric; prompt variants, normalisation, case selection and analysis templates | Document delivery is not calibration, coherent execution or ethics/rights clearance | Retain existing archive as delivered protocol documentation |
| [Case collection](../tracks/eval-case-collection_20260225/index.md) | Seven NZ derivatives and source/index fields; narrative versus retrospective-findings separation; selection taxonomy | AU missing; difficulty distribution 1 simple/3 moderate/3 complex; source fidelity/terms/privacy/QA and taxonomy disputes unresolved | Retain scientific admission/coverage dependency in CAW01–03 and TC03; do not mark accepted case collection |
| [Pilot calibration](../tracks/eval-pilot-calibration_20260225/index.md) | Pilot method and rubric calibration template | No admitted AU pilot, four admitted H0/H1 outputs, observed timing, ratings or amendments | Supersede duplicate plan into Track 05/CAW21–22; calibration remains prospective |
| [Scoring](../tracks/eval-scoring_20260225/index.md) | D1–D8 anchored rubric, rationale and N/A conventions; empty score/blinding schemas | No admitted/blinded cohort, sealed custody, primary scores or empirical agreement | Supersede orchestration into Track 05 and CAW20–22/TC06; keep empirical scoring outstanding |
| [Analysis/reporting](../tracks/eval-analysis_20260225/index.md) | Comparative, case-level, IRR, failure-mode and technical-report templates | Placeholder tables/conclusions; no admitted estimates or ranking | Reuse taxonomy/reporting questions in CAW22/25 and TC06; supersede old workflow |
| [Blocker remediation](../tracks/eval-blocker-remediation_20260803/index.md) | Fixture checks, freeze/runtime/slot/controller tools; consumed 0/2 negative study | Historical admission, private custody, source rights, genuine H8 and later offline custody/scoring transitions remain unresolved | Preserve completed engineering and the negative sub-study; parent research is not complete |
| [Data collection umbrella](../tracks/eval-data-collection_20260225/index.md) | Original incomplete plan; metadata already says `superseded` and `completion_claim:false` | No umbrella execution receipt; successors do not establish completion | Eligible for archive-as-superseded, with original incomplete state and successors preserved |

“Supersede” here is a recommendation to the receiving owner, not a track-state
change. The nine run plans, pilot/scoring/analysis orchestration and obsolete
umbrella may be retained as superseded incomplete history once their explicit
canonical handoff is received. No historical run becomes completed by this PR.

### Source cases and method conflicts

All seven current NZ case hashes reproduce the retained structural audit. This
shows byte continuity, not fidelity to original HDC decisions. Case 05 is called
`fall` in metadata and patient safety in the index; case 04 is called
`surgical` in metadata and perinatal/neonatal in the index. Do not change labels
to fill quotas. Existing HDC ethics authority is not reopened; the exact
source snapshot, permitted use and case linkage still require canonical admission.

The [H0 review receipt](../../evaluation/analysis/h0-review-receipt-20260808.md)
claims nine verified cases and recorded pilot completion. The dataset and blank
pilot log do not substantiate those claims. The
[claims-boundary note](../../evaluation/analysis/track6-claims-boundary.md)
likewise overstates what exists: there is a pilot protocol, not observed calibration.

Other conflicts are preserved for a future protocol, not silently repaired:

- Scientific protocol §3.10 selects simple + complex and says “both outputs”;
  the pilot track/rubric selects AU moderate + NZ complex and four outputs.
- Scoring track spec/plan names H0/H1/H2 for the agreement subset; the rubric
  and IRR template name H0/H1/H3.
- Legacy D1–D8 uses 1–5 ratings. Current
  [agent-panel kappa](../../tools/agent_panel_review.py) uses a 0–2 scale and is
  not a drop-in legacy scorer. No rescaling or synthetic agreement is produced.
- The omission, commission, structural, depth, specificity, bias and technical
  categories in the failure-mode document are a taxonomy, not observed rates.

## Canonical mapping and compatibility

| Reusable historical item | Canonical owner/interface | Required before numerical reuse |
| --- | --- | --- |
| Case/source identity, provenance and selection questions | CAW01–03; TC03; current dataset register | Exact snapshot, source rights, original/derived links, family grouping, duplicate/version and leakage checks |
| Structural rubric concepts and hard-gate reporting | Track 05 `benchmark_harness`; existing benchmark-case/harness schemas | Explicit canonical expected/candidate evidence and gates; no imported narrative score |
| Decision-time chronology and hindsight questions | CAW08–10; `faw10_d3_decision_view.assemble_decision_packet` | Exact source spans/version, recipient, cutoff and event/documentation/availability distinctions |
| Grounded cognitive-autopsy comparison | `cognitive_autopsy_comparison.cognitive_autopsy_inputs` and `compare_cognitive_autopsy` | Independently frozen synthetic reference manifest and genuine D3 view; real-case admission is separate |
| Model/harness contrast and failures | CAW04–07/21; TC04–05 | New justified estimand and freeze; exact admitted source/model/runtime/prompt/device; no inherited human benchmark |
| Temporal labelled-slot comparison | `timeline_comparison.comparison_inputs` and `compare_timeline_attempts` | Independently authored references and source spans, common harness, grouped partitions, complete observed attempt ledger |
| Concern, material omission, correction burden and paired uncertainty | CAW20–22; TC06 | Source-supported materiality labels and valid case-family denominator |
| Negative-results/reporting/reproducibility | CAW25; current benchmark receipts | Full failures/exclusions, explicit uncertainty and no pooling of different estimands |

Track 20 distinguishes actor, assertion, event time, recording time, availability
time and order. Its completed/failed/timeout/invalid/abstained states describe
observed attempts. The legacy adapter uses **unverified execution** for an
absent historical package; it does not manufacture a failed or abstained attempt
to pass the modern scorer.

The old RCA condition comparisons, present cognitive-autopsy questions and
temporal reconstruction metrics have different estimands. Ownership and method
reuse are appropriate; score pooling is not.

### Reuse and duplication decision

Existing [evaluation preflight](../../tools/evaluation_preflight.py) checks
hash-bound fixture envelopes and never unlocks a live study. The three historical
PowerShell preflight wrappers remain closed. The
[slot validator](../../tools/validate_phase4_slot.ps1) checks packaging and
eligibility for admission review, not execution authenticity.
[Prospective inventory](../../tools/prospective_inventory.py) is tied to its
synthetic planning schema. Existing `prospective_*` tools already supply the
narrow controller/admission implementation.

The new adapter reuses the bounded reader and preserves original CSV fields.
It cannot score, fetch sources, load a model, write custody evidence or admit a
cohort. It emits JSON on stdout and has no output-file overwrite option.
The old audit scripts are not executed because their defaults overwrite retained
CSV audits. No generic replacement is introduced.

The Track 05 registry remains unchanged at SHA-256
`289d609287adaca179decf9525ec66f576f2b479bba7b166e951c75498e6e572`.
This reconciliation supersedes its H8 “single human transcript” interpretation;
the linked file is an unfilled template. Changing the registry would stale
retained benchmark receipt hashes. Historical source bytes and failed results
are therefore preserved, with corrections recorded here.

## Negative studies and outstanding research

The separately frozen August prospective study retains a recorded first-slot
`incomplete_generation` at the 512-token cap and a second slot not attempted.
It admitted 0/2. Transport return code 0 did not establish complete generation.
Its public projection binds private evidence hashes; this reconciliation did
not inspect those private bytes. Its earlier two-pending-slot planning inventory
is a different stage and cannot overwrite the capture result. Do not retry or
change the consumed protocol's output cap retrospectively.

Track 12's later 14-slot negative generation study and Tracks 19/20's reported
document/timeline development results keep their own identities and limits.
They do not fill historical H0–H8 slots or establish a human comparator.
Open PRs #289–291 remain separately owned; no execution authorization changes.

Genuinely outstanding questions are source/rights and clinical temporal-label
admission; representative grouped reference cases; calibrated grounded
support/contradiction/omission assessment; paired model/verifier value and useful
coverage; case-family uncertainty and correction burden; and genuine human
observations if a future protocol requires them. They already have CAW/TC owners.

A new comparison is justified only when one of those questions has a specific
prespecified contrast, frozen protocol, admitted resources and a clear role for
the result. Recovering a complete historical package can support a bounded
reanalysis after admission. Re-running all nine historical conditions would not
repair the provenance of the original records.

## Receiving handoff

Receive the read-only adapter, tests, inventory and three-role review. Then
choose formal dispositions with the distinctions above. The safe recommendation
is archive-as-superseded for the old collection umbrella; preserve the completed
protocol archive; supersede duplicate incomplete execution/scoring/reporting
plans with canonical ownership; retain unresolved scientific dependencies and
the separately consumed negative study.

No archive move, shared-track completion, merge, release, new credential, paid
compute, private-data transfer or destructive history change is part of this PR.
