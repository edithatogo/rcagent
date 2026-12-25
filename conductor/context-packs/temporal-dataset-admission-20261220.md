# Temporal dataset admission — 20 December 2026

## Scope and fit

TC03 needs a reproducible public-source admission and source/template grouping
audit. Reuse canonical fingerprints and the existing separated producer/scorer
pattern. This increment inspects the original temporal-expression NLI CS1
ordering corpus; it does not add a temporal reasoner, execute a model, or rerun
MAVEN-ERE, the clock pilot or Track 12's consumed studies.

The author-linked repository is
`kunalkukreja21/temporal-expressions-evaluation-lm`, frozen at
`384ebf53ed5b4c53cc035c5f48d4d4693c06c509`. Its CC0 licence, CSVs, templates and
generator are separately identified. The public Hugging Face mirror is a
discovery source, not evidence that its flattened rows preserve template
provenance. Corpus bytes stay outside the repository. Only aggregate counts,
opaque hashes, source identities and independently authored code are published.

## Pre-implementation acceptance

- Bind all supplied CSV bytes to externally supplied SHA-256 identities and
  retain a separate acquisition receipt against the publisher's Git blob IDs.
- Match premise and hypothesis to one original template row and retain the
  published train/test template membership. Reject ambiguous or absent grouping.
- Audit every row before selecting complete training families. Preserve duplicate
  counts, conflicting labels, shared source text and family partition overlap.
- Keep predictor records limited to premise/hypothesis; labels, template roles,
  split membership and computed time differences belong to the scorer only.
- Expose test data only as aggregate admission evidence. Inspecting public test
  labels does not create an unseen or clinically qualified holdout.
- Keep event/document/recipient-availability quantities unlabelled when the
  corpus does not supply them. Patients and clinical cases are not invented.

TDD covers provenance mutation, label noninterference, complete-family selection,
malformed inputs, missing/ambiguous grouping and cross-partition shared sources.
Acceptance, evidence-integrity and safety/privacy agent review remain separate
from this lane's implementation checks. The root owns shared Track 20 records,
the final review panel and PR publication. No Track 12 plan, PR #289, dependency,
workflow or shared dataset register changes belong to this increment.

## Executed outcome

The public-source audit completed over 23,120 CS1 rows (16,980 train and
6,140 test), with 71 template rows and 67 represented template families. It
retained 99 repeated input rows and found no unresolved grouping, conflicting
references or exact cross-partition family/source/input overlaps. The frozen
first four complete training template families yielded 2,040 development rows.
All families share a generator; template separation does not establish generator
independence. Near-duplicate and pretraining independence remain unestablished.

The first direct acquisition failed at DNS and is retained. The authorised
connector fallback acquired all six pinned objects; local decoded byte counts
and Git blob identities matched the frozen plan. Raw source and derived views
remain outside Git. Only the 23,120-row opaque ledger, hashes and aggregate
receipts are published. No model executed and no held-out clinical claim follows.

Final focused checks observed 40 tests passing and 100% reader statement/branch
coverage, plus clean Ruff, formatting, ty, basedpyright, Bandit and Vulture.
Initial missing-module RED, coverage failure and transient infrastructure
failures remain recorded. Three-role review is coordinated by the root.

Safety review prompted a runner-only declared-directory containment repair. A
fake-repository synthetic regression failed before the guard and passed after
it. The original executed runner is snapshotted and its hash remains bound to
the earlier corpus receipt. The reader core and corpus audit are unchanged;
the actual acquisition/derived paths were external throughout.
