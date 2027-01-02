# Pedigree contract completion: independent boundary review

Date: 2027-01-02 (Australia/Brisbane). Reviewer: `/root/pedigree_contract_boundary_20270102`.

Input: working changes above verified rcagent master `ce1c1f6e7f7c3ff3c26301bcce5c21041876d7a4` in `/workspace/scratch/32465a5b8472/rcagent-pedigree-contract-20270102`. Scope: safety/privacy and evidence boundaries, supplied-source preservation, explicit format loss, and truthful implementation/qualification claims. Root AGENTS/CONSTRAINTS and the earlier admission/interchange review apply. I made no implementation edits and ran no tests. This review file is the only artifact I wrote.

## Disposition

The two targeted runtime repairs are correct within the inspected scope. One implementation-provenance finding needs disposition before a positive final recommendation. The dedicated contract suite was still being authored at this review and is not approved by this receipt.

### BND-01: rendered implementation version remains stale

Package and lockfile identify implementation `0.3.1`, and contract.json declares `implementation_version: "0.3.1"`. However, `src/renderer.mjs` still emits `{ renderer: "rcagent-pedigree", version: "0.3.0" }` in SVG source metadata. The actual source schema is already retained separately in `source.schemaVersion`, so the unqualified renderer version appears to identify the implementation that generated the artifact. This would leave newly generated SVGs labelled as the prior implementation. Update and independently test renderer implementation metadata, or explicitly establish and document a different stable meaning for this field. Parent has been notified; this is an evidence/provenance issue, not a finding of clinical-data leakage.

## Accepted repairs and regressions

- `leaves()` now returns the current JSON pointer for an explicitly supplied empty container. Reduced export retains its default refusal, explicit acknowledgement and sorted field-specific receipts. The four new tests distinguish empty root/person/nested collections from omitted optional collections in both formats, compare default refusal with acknowledged receipt, and check source integrity. No inferred field or permission is added.
- `formatAge()` formats the supplied status/value first and then appends any supplied assessment date, including when the age is unknown or not recorded. Gestational reading rows now retain the assessment date's distinct source references, matching ordinary-age handling. The twelve new cases cover ordinary/gestational observations, three statuses and two themes, and inspect captions, reading text, exact metadata and source nonmutation. No age, date or outcome is calculated.
- Existing host admission is untouched: literal synchronous per-operation approval remains required for clinical records. Loss acknowledgement remains a format decision, not data-use or disclosure authority. Metadata/reading text retain the source classification.

## Observed evidence and claim limits

I inspected the preserved logs: the pre-repair focused run reports 114 tests, 100 pass and 14 fail; the repaired run reports 114 pass, zero fail, skip or todo. The failing cases specifically identify the missing empty-container paths and assessment-date/provenance text. I did not rerun them. This supports the two repairs and does not establish the still-pending contract suite, whole-package coverage, hosted-browser execution, or clinical qualification.

Contract metadata, README, contract-testing documentation and engineering skill correctly distinguish schema `0.3.0` from implementation `0.3.1`, fixed independent requirement handlers from self-derived expectations, and Node checks from browser/source-review/clinical authority. The stated 15 requirements assign all 21 capability keys once. The docs' descriptions of the dedicated suite remain contingent on inspection and execution of that suite. Full completion should cite the final execution and receiving receipts rather than this intermediate focused run.

## SHA-256 of inspected inputs

Paths below are relative to the snapshot root unless absolute.

| Input | SHA-256 |
| --- | --- |
| `packages/mermaid-clinical-diagrams/src/annotations.mjs` | `0fe890a6df86fb9396fb6f90c0919f778a1c27c398afd5a39fce1e2f5403e9d9` |
| `packages/mermaid-clinical-diagrams/src/interchange.mjs` | `81122f212f5ade766f363b3e299d6162875a8ff12292a558ac112ca2952e9580` |
| `packages/mermaid-clinical-diagrams/src/renderer.mjs` | `0754ace6cde620d788131e7cc20f583e61981794dc0bc6e00de46a212ab113a3` |
| `packages/mermaid-clinical-diagrams/test/expanded-domain-acceptance.test.mjs` | `ff197a9f5e7e9350f1e356ccd09231992a4b9c6a465e383abfcb9de73e31c7f0` |
| `packages/mermaid-clinical-diagrams/test/interchange.test.mjs` | `5807594461ad9ff80596f94b142353ba0a74d9525c5d5d5d96c07c6c86b20ad7` |
| `packages/mermaid-clinical-diagrams/contract.json` | `57a3fa71ec3cad3e1c42450c1084c2a33cdf8280687559e30ccf5b7c0d8fe18a` |
| `packages/mermaid-clinical-diagrams/README.md` | `7abd7a9ff4fc68d977a1fcde521700c35528a79f9874210cc1acbbe232f0c255` |
| `packages/mermaid-clinical-diagrams/docs/contract-testing.md` | `028d5212b612b9b2eb26f412678d09b143ff15c72c81a8f1a349dbc3e7bac9fa` |
| `packages/mermaid-clinical-diagrams/docs/interchange-and-admission.md` | `20a3acdc4902c013bb7e7b20a9b65250709c23811e1b0aa810429b1bfc106baa` |
| `packages/mermaid-clinical-diagrams/package.json` | `786f34f98eb7ab17f4dd7dd75c795bfb999c417efaf7db354d78764a5dc6b317` |
| `packages/mermaid-clinical-diagrams/package-lock.json` | `690341dadd61777b875edf74354f76f40f0d7ca39d783a2eb0f67e70bcc1d202` |
| `skills/mermaid-diagram-synthesizer/SKILL.md` | `b0b0e27d32bddbe922f7ccfb4919228a524196c877da1b701bafaa17de2f7a09` |
| `/workspace/scratch/32465a5b8472/pedigree-contract-red-20270102.log` | `d23d6636d05b8ca636e32edc32b4abfb8184c2b36fdb3c2425ff5c109e16fcc1` |
| `/workspace/scratch/32465a5b8472/pedigree-contract-focused-green-20270102.log` | `ad45f841022b8494015060bf3948116317f871b42d20e0b5c9411c0bee2441ce` |

No human or clinical validation is asserted by this agent review.

## Final patch disposition — 2027-01-02

**Accepted within this reviewer role. No unresolved safety/privacy or contract-boundary finding remains in the exact reviewed patch.** This section supersedes the intermediate disposition above while preserving the finding and its evidence.

### BND-01 resolved

The renderer now emits implementation version `0.3.1`. The independent `PED-SVG-001` handler compares the emitted version to the package implementation version while separately asserting source schema `0.3.0`. The preserved pre-repair version check fails specifically on `0.3.0 !== 0.3.1`.

I also independently read all 24 already-generated SVG artifacts, checked their byte lengths and SHA-256 values against the final render manifest, and parsed their metadata. All 24 hashes/lengths match. Every artifact identifies implementation `0.3.1`, `clinicalQualification: "not-established"` and `conformance: "documented-source-profile"`. This was read-only artifact verification, not a new rendering or test-suite run.

### Final contract review

I read all of `test/contract.test.mjs`, including the final assertion refinement. The fixed registry registers 15 actual handlers independently of the editable manifest; its declaration guard checks exact requirement-to-handler and capability ownership, all 21 capability states, package/lock/schema/runtime identities, public exports, required paths and commands. Forty-five negative declaration/artifact/handler cases require the intended diagnostic. Removing a requirement cannot remove its independent handler.

The public behavior handlers exercise their own asserted outcomes and rejections, including real native registration/recovery, source preservation, reported versus unknown age observations, explicit parental slots and field-specific losses. The admission handler uses labelled synthetic placeholders, rejects default clinical use, nonliteral/asynchronous approval and parse-only authority for rendering/export, and checks preserved source classification and frozen approval inputs. The existing full admission suite remains part of the mandatory full gate and supplies its broader public-path matrix.

The final SVG handler additionally pins both public qualification fields to `not-established` and `documented-source-profile`. This closes the nonblocking refinement raised during final review: drawing/source-profile qualification cannot silently become a clinical-qualification claim in rendered metadata while only the manifest remains guarded.

README, contract metadata, contract-testing guidance and the Conductor completion record describe the reviewed implementation accurately. They retain separate schema and implementation versions, explicit reduced-format loss, synthetic-data limitations and host authority, and keep browser, source-review, clinical and receiving evidence separate. The Conductor record does not substitute historic browser or receiving results for this patch.

At this review cutoff the integrator reported the original dedicated suite as 60/60 and the full gate before the final two assertion additions as 421/421 with 99.75% lines, 98.56% branches and 98.74% functions. I do not claim those as my own executions. The exact revised-file full gate was still running; the receiving receipt must bind its completed results and separately executed hosted checks. This source review does not certify pending execution, merge, publication or clinical authority.

### Final inspected SHA-256 identities

The annotation, interchange, regression, contract, README, package/lock, documentation and skill hashes in the initial table remain unchanged at this review. Additional or changed inputs:

| Input | SHA-256 |
| --- | --- |
| `packages/mermaid-clinical-diagrams/src/renderer.mjs` | `663f87f82eb7a7589064350027d1ee5065df56d141aca8258ff73b3f817a9084` |
| `packages/mermaid-clinical-diagrams/test/contract.test.mjs` | `5498fb68696c981c9cd3ccbbc1e92d5476af1045ea2616f3ff24428b6d5ebe4f` |
| `conductor/tracks/investigation-representations_20261130/pedigree-contract-completion-20270102.md` | `61353b41a1415dd2272a09395c9ddfede2e91225192db8e55edc02fe1a14f859` |
| `/workspace/scratch/32465a5b8472/pedigree-renderer-version-red-20270102.log` | `1d6dbfc6d53355a1d6137b9c780f5cb9081e7522afa06f0802aed3778232b3f7` |
| `/workspace/scratch/32465a5b8472/pedigree-contract-render-final-20270102.log` | `b75b0df832a760cd978197bcfc677ddb12efd04ba72ea8c39c7d9954f2b02730` |
| `/workspace/scratch/32465a5b8472/pedigree-contract-rendered-final-20270102/manifest.json` | `6ca98ce84821ec8affefde0bb1ba7be75e31ed846d389533e503bcc7f4e7caef` |

The manifest binds the 24 individually verified SVG artifact hashes; its source inventory binds the repaired production inputs. No further test sweep or production edit was performed by this reviewer.
