# CM01 A/B contract reconciliation — D receiving brief

**Disposition:** preserve A’s existing public contracts and receive selected B components through distinct modules and names. This is accepted engineering review input and a proposed receiving plan. No integration, production edit, new test pass, release, or clinical qualification is claimed.

**Authority:** D owns shared contracts and receiving. The current request authorises documentation preservation and read-only ownership inspection only. Do not duplicate ongoing A production, qualification, or generated-v2 preparation work.

## Current handoff and ownership

At the read-only inspection on 2 January 2027 UTC, `/tmp/pedigree-receiving-recovery-3dbb` was on `receiving/pedigree-recovery-implementation-20270102` at `39af10d46d08f4f89c2ebc81b6d75653365f9c32`, with a clean working tree at 08:56:15 UTC. A second read at 08:58:58 UTC found **558 status entries** (539 staged additions, nine unstaged modifications, seven staged-and-unstaged modifications, one added-and-modified file, and two untracked entries). These include B evidence and shared conformance, analytical, interchange, public-type, and consumer-test files; the two untracked entries are the new analytical adapter and its test. Treat this checkout as in use. This observation neither identifies the writer nor establishes completed integration or qualification. Its explicit receipt is:

`conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/receiving/d-native-20270102.json`

That receipt assigns `owner_lane: D-integration` and status `receiving_candidate_requires_fresh_hosted_qualification`. It records master receiving, the readonly/browser corrections, a declaration red control, installation exit 137, and subsequent unobserved results. The newer HEAD recovers historical evidence; it does not establish new qualification. The package diff from that merge’s first parent was empty at inspection.

`/workspace/scratch/3dbb751abb4c/generated-v2-preparation` was detached at A `2cb726ef8a58882d651c032b64a408ca42aab49c`, with untracked `evaluation/pedigree/`. Its `evaluation/pedigree/generated-v2/recovery-receipt.json` records six recovered case sources, zero production invocations, reconstructed preparation artifacts, missing original oracle hashes, an uncollected session receipt, no dispatched runner, and no prior freeze or commit. The reviewed files contain no explicit named owner or active lease for that directory. This absence does not transfer ownership: leave the preparation work with the existing A/D workflow. No live worker activity is inferred from files or Git status.

See `CM01_Handoff_Ownership_Check.json` for paths, hashes, observations, limits, and command provenance. The prior report’s `2e51354` base reference is historical; D must select the actual receiving base.

## Frozen candidate identities

| Candidate | Published anchor | Local equivalence established before outage |
|---|---|---|
| A, PR388 | `2cb726ef8a58882d651c032b64a408ca42aab49c` | All 92 clinical-package files equal the package in local `08ba6a0648cd60f0b0b126b30b7183be92c7b266`; other repository files differ |
| B, PR391 | `0222376fac1cb635f79a106e873492996002213a` | Full tree equals local `0b926370b54ffd61d5fa74f2733c4f905ac75d53`: `32a2624800223ea3e30613412c5de3eff2af4f4d` |

## Incompatible contracts to preserve

| API | A contract | B contract | Receiving constraint |
|---|---|---|---|
| `assessPedigreeConformance` | `source-preserving-canonical-v1` / `nsgc-2025corr-assertions-v1`, version `1.0.0`; `results/status/structuralValid`; returns structural failure; admission operation `validate` | `nsgc-2025corr-source-assertions`, revision `1`; `diagnostics/state/structuralValidity`; throws structural failure; operation `export` | Keep A root function and types. Retain B evaluator under a distinct module, initially outside root exports. |
| `projectPedigreeAnalysis` | `autosomal-dag-v1`, version `1.0.0`; nested assumptions; explicit unobserved-parent model; `allowLoss`; null base-hypothesis selection; field losses and `retainedSource` | `explicit-diploid-autosomal-v1`, revision `1`; top-level assumptions; complete two-parent-or-founder model with abstention; `canonicalSource`; external kinship2 boundary | Keep A root function and types. Preserve B strict projection inside a separate engine adapter. |

A profile: `qualification/notation-profile-v1.json`, SHA-256 `65787260d98d24108e673baf18751ebf0e5d10b6d0a6b44c21fb7422d5729b6d`.

B profile: `qualification/standards-interchange/notation-contract.json`, SHA-256 `12f079dd304a46920826ba1325c7a8b8d1b2df2176f29cbd8cb5c85f4e8a293c`.

Identical state vocabulary does not imply equivalent judgments. Missing findings, carrier assertions, absent proband focus, bounded gender terms, outcome applicability, adoption/multiple births, gestation/donation, hypotheses, and temporal extensions differ. Preserve original rule IDs and source locators; do not pool the profiles or translate states mechanically.

## File-level receiving proposal

Paths are relative to `packages/mermaid-clinical-diagrams/`. These are recommendations for D; none has been implemented by this review.

| Files | Smallest compatible action |
|---|---|
| A `src/conformance.mjs`, `src/analysis.mjs`, `src/interchange.mjs`, current tests/types | Preserve current semantics and your readonly/browser repairs. Any accepted defect correction belongs to the existing A owner with a separate regression and receipt. |
| B notation contract and conformance implementation/tests | Preserve contract bytes and history. Use distinct implementation/test filenames, e.g. `src/conformance-source-assertions.mjs`; keep alternative assessment nonpublic initially. |
| B analytical implementation/tests | Adapt into `src/kinship2.mjs` and a distinct engine test. Keep B’s strict projection internal; expose request/result/inverse APIs separately. |
| `src/interchange-profiles.mjs` and distinct profile tests | Layer over A’s current legacy conversions; initially expose the separate profiled conversion functions. Avoid changing A export/import dispatch in this increment. |
| `src/index.mjs`, `index.d.ts`, contract and packed/type consumer tests | Add new symbols with noncolliding types and exact inventories. Proposed first increment: 18 existing A exports + five B engine symbols + six B interchange symbols = **29**, not a tested count. |
| Package, lock, schema, native/browser files and shared Conductor records | Keep D/A receiving versions and authority. B’s 0.3.2 configuration must not replace the 0.4.0 candidate or schema 0.3.0. |
| B evidence and standards registry | Retain original sources, failures, byte-preservation rules, and hashes. Explicitly reconcile the Phenopackets version/pin and bind any adapted source to new receipts. |

B handoff patch SHA-256: `6cb0c2d324cbfee17a4b958b007ad85b32169d625708f38751c24b260ed32ae7`. The completed pre-outage `git apply --check` returned **1**, failing `src/index.mjs`, `index.d.ts`, and `test/fixtures/packed-consumer.mjs`. It also introduces conflicting assessment/type names and B-specific consumer assumptions. Use it as an exposure/acceptance inventory; reconcile its hunks manually.

The five proposed B engine exports are `PEDIGREE_ANALYSIS_PROFILE`, `PedigreeAnalysisError`, `createKinship2Request`, `acceptKinship2Result`, and `pedigreeInverseLimit`. The six interchange exports are `PEDIGREE_INTERCHANGE_PROFILES`, `getPedigreeInterchangeProfile`, `exportProfiledPedigree`, `importProfiledPedigree`, `reconstructPedigreeFromReceipt`, and `assessGedcomParentageAssertion`. Any public naming refinement remains D’s decision.

## Regression risks and evidence limits

1. **Assumption contradictions — code inspection only:** B lacks A’s explicit unresolved-consanguinity check; A lacks B’s explicit MZ-founder contradiction guard. These need discriminating regressions in the owning implementation. No runtime reproduction was completed here.
2. **Contract drift:** preserve missing-parent policy, null/base hypothesis selection, source/conditional assertion ledgers, field losses, admission operations, readonly guarantees, and failure/result shapes.
3. **Interchange semantics:** preserve categorical versus quantitative FAM, zero versus missing sentinel, string versus numeric enum profiles, explicit parent/sex mappings, unsupported contribution rejection, and canonical sidecars.
4. **Sources:** A donor/outcome correction paragraphs 4/5 conflict with B 3/4; primary-publication disposition was not completed. B’s declared Phenopackets target is 2.0.0 at `dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae`, not a verified 2.0.2 receipt.
5. **Qualification:** B’s reported zero new-module diagnostics coexist with a retained 685-diagnostic full-production failure on its own baseline. B’s package and E4 receipts cannot qualify adapted A+B source. Current A type, Node/coverage, installed-consumer, and hosted gates remain with D/A.

| Evidence | Safe statement |
|---|---|
| A E1 | 12 rules (8 NSGC, 4 project); retained 17/17 test rerun; no extra independent observations |
| B E1 | 14 rules (10 NSGC, 1 GA4GH, 3 project); reported 44 combined notation/analysis/interchange groups are not an E1-only denominator |
| B E4 | Retained 7 passing families, 221 ordered cells, 1,189 transmission configurations; arithmetic independently checked, no fresh numerical execution or complete hash revalidation here |
| A E4 | Supplement declares 6 projection cases, 48 numerical checks, 30 genomic checks, and two later aggregate rejection fixtures; full recount unfinished |
| Maintained comparator | B identifies unchanged CRAN kinship2 1.9.6.2; A identifies a separate selected-source route at development pin `4fd94a14…`. Preserve route/source distinctions and failed attempts. |

## Immediate action for D

Reconcile these recommendations with the already observed in-progress changes; do not start a parallel implementation. Use this brief to assign file-level decisions within the existing ownership. Preserve both exact profiles, select only compatible B additions, resolve the two analytical regression risks and source-pin disagreements, then qualify the chosen combined source through the owning lane. This document does not dispatch that work or claim it has occurred.

The complete accepted review and historical machine findings are preserved as `CM01_AB_Prior_Review.md` and `CM01_AB_Prior_Findings.json`. The historical field `aggregate_report_saved: false` describes the original offline boundary; the later save receipt records this archival operation separately.

