# Document and timeline follow-up — 13 December 2026

Date basis: Australia/Brisbane. This increment continues the authorised work in
Tracks 19 and 20 under the existing Track 12 scientific and Track 13 assurance
owners. It addresses the remaining bounded engineering gaps, acquires one real
labelled layout-development slice and reconciles relevant waiting PRs. It adds
no model inference, clinical records, external model calls or paid compute.

## Completed work and evidence

| Need | Delivered evidence | Remaining qualification |
| --- | --- | --- |
| DocLang coordinate/text mapping | [Reviewed projection and replay](../../evaluation/results/doclang-projection-20261213/README.md) of the unchanged 2 December export; all literal text/box/span/order comparisons match | Other document structures/transforms, actual preprocessing attestation and transcription/layout accuracy |
| Reusable execution and timing | [Exclusive synthetic runner and actual exercise](../../evaluation/results/document-run-20261213/README.md); four expected child outcomes retained, repeat launch refused | Model/runtime identity, repeated device measurements, stronger process/memory/network containment |
| Labelled document source | [Actual DocLayNet inventory](../../evaluation/results/doclaynet-development-20261213/README.md): 963 patent training pages, 13,677 layout annotations, actual PNG dimensions checked | Other document categories, Footnote labels, cross-source grouping/leakage, table/retrieval and temporal qualification |
| Dataset registry | [Scoped development admission](../research/cognitive-autopsy/component-datasets.json), exact payload/runtime/source/rights identities and all-row accounting | Collection-wide or unseen-test admission remains false |
| HDC selection | Metadata and full file inventory rechecked at the same pinned revision; no selected case-text or temporal-reference bundle located | The location/version of the intended case-text/annotation bundle |
| Waiting related PRs | #239, #260 and #261 reviewed at exact source heads and normally merged | Other clinical/policy/decision owners retain their unrelated open PRs |

The new helpers are `tools/doclang_projection.py`, `tools/document_run.py` and
`tools/doclaynet_admission.py`. They compose existing evidence, capture and
persistence primitives. The optional dataset environment has a separate hashed
lock; the core dependency lock, canonical schemas, consumed study protocol and
CI gates are unchanged. No historical experiment was rewritten.

## Mapping and execution boundaries

The projection accepts only the declared full-page resize of a flat, text-only,
single-page DoclingDocument 1.12.0 export. It binds raw PDF, PNG and export bytes
to an externally held profile fingerprint. Exact rational outward rounding maps
the 512-grid coordinates to the declared original frame. Positional JSON-pointer
identities and body-defined order determine fresh UTF-8 spans. Quantised boxes
remain quantised; image dimensions and the preprocessing operation are not
independently authenticated by the pure helper.

Review found and corrected a real pointer defect before receipt generation:
using a dictionary of declared `self_ref` values could have accepted an invalid
reordering of the raw text array. References now must agree with actual array
positions. Tests reject an inconsistent permutation and preserve semantics for
a valid reindexing with rewritten body pointers.

The runner exclusively claims one private root/run identity, stores its plan
and each start before invoking the existing direct-child capture, and retains
every expected attempt in inspection. Existing or incomplete run identities
cannot be resumed or overwritten. Missing, interrupted and malformed outcomes
remain distinct. A local owner can still rewrite evidence and recompute hashes;
this is not tamper-resistant storage, global exactly-once execution or an egress
sandbox. Artifact hashing is outside the child timeout and can warm caches.

Review-driven regressions also corrected contradictory result states, malformed
disposition values, oversized plans that the inspector could not read, and a
boolean start ordinal that compared equal to integer zero. A numeric metaclass
bypass was reproduced in the public geometry and timing APIs, then fixed using
exact built-in type identity before any overridden operation. The regressions
require that no custom numeric callbacks are invoked. Generation output remains
retained when only its duration or throughput is unusable.

## Selected dataset admission

The actual publisher payload is
`docling-project/DocLayNet-v1.2@0daf93102e2efce76c3e11a274a5e0d0969391d3`,
`data/train-00060-of-00072.parquet`, SHA256
`788fc9297237716dbd24ce7051e303a4f99fd14d11c17b84fdf930661630887e`.
Its 289,954,194 bytes matched the publisher LFS identity. Every planned row was
visited; all 963 PNGs decoded at 1025 by 1025 pixels. All 13,677 raw layout
annotations remained eligible under the declared COCO frame, with zero geometry
exclusions or rejected rows. The full compact inventory is retained.

All selected pages are **patents**. There are 121 exact original-filename groups,
with 1–29 observed pages per group, and ten observed layout classes; Footnote is
absent. No within-shard duplicate image IDs or image/PDF bytes were found. These
facts do not establish independent document families or cross-shard uniqueness.
The PDF check is signature-only. Auxiliary PDF text is not used as human
transcription gold, and no temporal or reading-order reference is inferred.

The publisher's CDLA-Permissive-1.0 licence and exact primary source identities
are retained. Dataset page/image/PDF payloads are not published in this repo.
DocLayNet material occurs in Granite Docling training; this selected training
slice supports development and acquisition-pipeline checks only. It is not an
unseen benchmark or a representative incident-document cohort. Collection-level
`admitted` flags remain false; the registry names the admitted slice separately.

The first reader invocation failed during import because the initial optional
lock omitted `jsonschema`, an existing evidence-core dependency. It created no
run directory and traversed zero rows. The original script, plan, lock and
failure record are preserved in the bundle's `initial-attempt/` directory.
The corrected, separately identified execution pins that dependency and its
transitive versions, checks every planned runtime distribution and completes
under a new plan hash. Prior metadata exploration is explicitly recorded; this
was not a sealed preregistered benchmark.

Independent review rehashed the plan/summary/inventory, checked all source/runtime
bindings, recomputed all 963 page-inspection fingerprints and reconciled the
counts. It did not claim a second image-decoding pass or another model run.

## HDC and comparative study state

The connected HDC-intended mirror remains at
`3f28e54c743539bad93a41cb99129f42dbcf8f35`. Its complete 123-entry inventory
(108 files and 15 directories) and
exposed aggregate/index configurations do not supply a selected case-text or
adjudicated temporal annotation bundle. No clinical rows were read. The continuing
input request is for that bundle's location and exact revision. Existing ethics
approval is retained; it is not requested again.

The earlier dataset candidates and exact local-model registrations remain in
force as planning records. The four Granite roles—Docling 500M and 2B conversion,
Vision extraction and visual embedding retrieval—retain separate qualification
requirements. This increment adds no performance result for those models. The
historical single 500M feasibility run is still one synthetic page on its recorded
host, not a consumer-laptop or Actions performance qualification.

The earlier 14-case, 28-attempt rules/control timeline experiment remains the
received deterministic baseline. No new timeline cases or learned/frontier arms
were executed here. MIMIC GitHub code remains distinct from permission to access
credentialed records or the existence of appropriate temporal gold labels.
Rules, statistical/classical NLP, clustering, encoders, local generation and
frontier substitutions still require the study's matched inputs, labels,
family splits, uncertainty/error analysis and complete attempted-run denominators.

## Related PR receiving

| PR | Exact reviewed source head | Normal merge commit | Source Quality |
| --- | --- | --- | --- |
| [#239](https://github.com/edithatogo/rcagent/pull/239), timeline Q&A | `fa27cd08a48d1095cf29c2bc7417d2d56e9760c0` | `c71992bebe0ccd470550fe385e89418f88e00e55` | [48222828753](https://github.com/edithatogo/rcagent/actions/runs/48222828753) passed |
| [#260](https://github.com/edithatogo/rcagent/pull/260), selector/Docling regressions | `2ddf8fbfd5094c4da877d76412dd7ec81ef6d7d3` | `f28cf70fe33f57b89a5cadd612ce5f04eb17456f` | [48323490468](https://github.com/edithatogo/rcagent/actions/runs/48323490468) passed |
| [#261](https://github.com/edithatogo/rcagent/pull/261), evidence/release/process regressions | `fa7ea5d762341f97d273a50ce7643dcb64178d59` | `a9a322a0938d5f2f84b132163681f1fb37efecaa` | [48329558554](https://github.com/edithatogo/rcagent/actions/runs/48329558554) passed |

Independent read-only review reproduced the relevant governance checks, 19 tests
for #260 and 90 tests for #261. The reported truncated SHA in #239 was not present:
all six printed hashes had 64 characters and four source-document hashes matched
the exact historical bytes. The two preappend receipt hashes were length-checked,
not independently reconstructed. That distinction is recorded in the PR body;
the false-positive thread was resolved without rewriting a source digest.

No branch-protection bypass was used. The source branches were auto-deleted and
confirmed absent after fetch/prune. Optional Offline AI checks were cancelled;
they are not successful executed scans. Receiving #239 Quality passed all nine
jobs; the combined #261 receiving run has its separate live outcome in GitHub.
Intermediate concurrency-cancelled runs remain cancelled, not promoted to passes.

## Verification and current receiving authority

The focused suite passed **171 tests**, with **96.41% branch-enabled coverage**
over the three new helpers. Independent reviews passed 67 projection, 70 runner
and 34 admission tests. The full unchanged local gate passed Ruff, formatting,
ty, strict basedpyright, zero-debt/security checks, Vulture, governance and all
seven deterministic regression cases. Its full pytest phase reported **5,114
passed, 52 failed and 12 skipped**, with **94.45% branch coverage**. The 52 failures
are existing Unix-socket paths; a direct `socket(AF_UNIX, SOCK_STREAM)` probe
fails with `PermissionError`, errno 1, in this host. The failures and exact log
hash are retained in the machine receipt. No skip, exclusion or gate was added.

An earlier ad hoc `ty check` omitted the repository's explicit checked paths and
reported 19 diagnostics in historical optional experiment/quality scripts outside
the configured full-gate scope. Re-running the documented scoped commands passed.
A new unnecessary-cast diagnostic introduced by the stricter identity guard was
fixed directly; no typing baseline was enlarged.

[The machine receipt](20261213-document-timeline.json) binds current source,
test and observed-artifact identities and records failed attempts separately.
The associated [PR #265](https://github.com/edithatogo/rcagent/pull/265) is the authority for exact hosted check outcomes and
normal native merge. This committed source snapshot does not assert a future
merge or rewrite itself to claim its own receiving commit. Hosted full matrix,
combined coverage, conformance and applicable security/privacy checks must pass
before the authorised merge. The final PR body and owning issues record the
observed receiving result and branch pruning.

## Remaining work

DE03 remains partial for broader documents/transforms and repeated target-device
or optional Actions measurements. DE04 remains partial for representative layout,
table and retrieval slices and leakage audits. DE05–DE06 remain open for larger
or specialised model arms and measured ingestion-induced timeline loss.

TC03 awaits the intended clinical case-text and temporal-reference bundle; TC04
retains learned extraction and local arms; TC05–TC06 retain matched frontier
comparisons, calibration, critical errors, correction effort and adaptation value.
These are explicit empirical/input dependencies. A software or metadata pass
does not close them. The policy/death-review, CTG, blood-gas, spirometry and native
decision lanes keep their existing owners and separate PRs.
