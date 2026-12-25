# CAW20–22 source-bound scoring contract

Status: synthetic engineering implementation; no empirical or clinical qualification.

## API and input ownership

`score_cognitive_autopsy(manifest, observations, ratings, *, expected_fingerprint)` consumes a frozen synthetic-only manifest, complete supplied outputs and a separate output-bound agent-rating submission. It performs no I/O, model inference, data acquisition or semantic judgement. It composes the public D3 packet assembler and existing canonical fingerprints.

The manifest uses schema `cognitive-autopsy-scoring-1.0`, source class `caller-declared-synthetic-only` and reference origin `separately-authored-visible-development-fixture`. Its rubric fixes the version, agent-authored synthetic reviewer class, author-labelled adjudication status, minimum useful coverage, bootstrap seed and resample count. Exact external digest equality binds all these inputs; it cannot establish historical pre-registration.

Each slot declares an ID, root case family, natural/injected error stratum, complete D3 case and source-linked inventory. The inventory contains unique item/event identities, the full exact admitted evidence reference and an author-declared materiality flag. Every D3-visible patient/family concern must be represented. Additional critical facts are a frozen declared selection, not a certified exhaustive record. Family labels are caller declarations. Equal case IDs and equal source-byte digests cannot cross declared families.

Observations use schema `cognitive-autopsy-score-observations-1.0` with supplied/fixture/replay provenance. Every frozen slot appears exactly once with a D3 view fingerprint, generator status, claims, verifier status and per-claim decisions. Statuses are completed, failed, timeout, cancelled, invalid, abstained and unattempted. A noncompleted generator has no claims and an unattempted verifier. A noncompleted verifier has no decisions. Every completed verifier supplies retain/block/abstain for each claim. Invalid submissions fail closed; callers must retain actual malformed-output attempts using the explicit invalid status, not erase them.

Each claim has its ID, bounded text and only D3-visible evidence event IDs. Separate ratings bind the entire observation fingerprint and each exact claim fingerprint. They assign supported/contradicted/insufficient, covered inventory IDs and material-error categories (unsupported attribution or misleading learning). Every supported rating requires a nonempty visible source witness. Only a supported claim can cover a reference item, and it must cite that item's visible source event. This checks reference consistency, not the truth of the rating.

## Outcomes and missingness

Generator and generator-plus-verifier arms share the full planned-slot denominator. Report source-supported precision jointly with useful inventory coverage and documented-concern recall. Supported, contradicted and insufficient-evidence claim counts remain separate. Unsupported-attribution and misleading-learning counts remain distinct; a claim with both categories contributes once to the combined material-claim-error count. The frozen coverage floor is a research eligibility criterion; zero coverage never passes even if the supplied floor is zero. The scorer does not choose a winner.

For completed outputs, an absent material inventory item is a **documentary material omission**. This says nothing about care actually delivered. Failed, unattempted and other noncompleted slots retain a separate unassessed-item/slot count; they are not silently scored as clean or equated with observed omissions. A labelled material-error-or-unusable composite counts an observed material claim error, documentary omission or unassessed output. It is an engineering study estimand, not clinical error incidence.

Verifier metrics target reference non-support, not clinical falsehood or material error. They separately count supported claims removed, non-supported claims removed/retained, and contradicted versus insufficient-evidence claims evaluated/retained. Material-error categories are scored separately: a source-supported claim can still have a misleading-learning rating. False blocking includes explicit block and abstain on a supported claim. A verifier failure is separately reported as supported output withheld for failure; it does not acquire a successful detection or false-block label. Naturally arising and injected errors are never pooled. Their provenance is supplied and explicitly unverified: fixture errors cannot estimate natural hallucination prevalence.

## Paired family uncertainty

Calculate per-slot differences (verified minus generator), average within family and then weight declared families equally. Paired effects cover the named error-or-unusable composite and useful coverage. A seeded standard-library percentile bootstrap samples whole family-mean pairs with replacement. It never samples variants as independent cases. Two or more declared families are required for a numerical interval; otherwise intervals are null with an explicit warning. Even with multiple authored families these are descriptive resampling intervals, not validated population confidence or demonstrated case independence. The exact estimand, seed, resamples and family deltas are retained.

Bounds are 64 slots, 128 claims/inventory items per slot, 100–10,000 resamples and a bounded aggregate JSON envelope. Resource limits reject oversized/cyclic inputs before canonical hashing. Errors are generic and do not echo source material. Receipts retain identity fingerprints and counts without raw source or claim text.

## Limits and receiving

No claimed support is promoted to clinical truth, patient benefit, adequate response, preferences, blame or a model qualification. Reviewer class remains agent-authored synthetic. Human observations, independent clinical adjudication, calibrated semantic verification, actual generator execution, resources and scientific pilot evidence remain separate prerequisites. PRs #289–291 and their frozen studies are unchanged. Full work-package completion, protected receiving and merging remain with the integration agents.
