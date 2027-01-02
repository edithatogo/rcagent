# Pedigree source-assertion application profile, revision 1

This project-owned specification selects **`nsgc-2025corr-source-assertions`,
revision `1`**, for the candidate 0.4 conformance API. **MUST**, **MUST NOT** and
**SHOULD** describe this software profile, not an endorsement by NSGC, GA4GH or
HL7. Canonical schema **0.3.0**, the legacy 0.1.0/0.2.0 contracts, the software
package version and this profile revision are separate identifiers. Revision 1
of a profile does not designate a 1.0 software release.

The authoritative machine-readable
[rule map](../qualification/standards-interchange/notation-contract.json) is
`nsgc-2025corr-source-assertions` revision 1, SHA-256
`12f079dd304a46920826ba1325c7a8b8d1b2df2176f29cbd8cb5c85f4e8a293c`.
Its 14 rules comprise ten NSGC-linked rules, one draft GA4GH-linked rule and
three project rules. This is a bounded assertion inventory, not the denominator
of all NSGC conventions. The canonical [grammar and schema](pedigree-v0.md),
[symbol profile](symbol-profile.md) and
[interchange contract](interchange-and-admission.md) remain normative within
their declared scopes.

The earlier [12-rule profile](../qualification/notation-profile-v1.json),
`rcagent-pedigree-notation-profile` version 1.0.0, remains historical evidence.
Its SHA-256 is
`65787260d98d24108e673baf18751ebf0e5d10b6d0a6b44c21fb7422d5729b6d`.
Reports using `source-preserving-canonical-v1` or
`nsgc-2025corr-assertions-v1` MUST retain those original identities. They are not
aliases of the current profile. This deliberate change is confined to an
unreleased candidate API; it does not change the qualified 0.3.2 beta or migrate
canonical records.

## Five separate layers

| Layer | Contract |
| --- | --- |
| Clinical semantics | Supplied people, observations, typed relationships, provenance and uncertainty remain distinct. Software does not certify their truth. |
| Notation | Applicable 2025 corrections override 2022 content; the 2008 resource remains the basis for unchanged conventions. Conflicts produce diagnostics. |
| Syntax | Versioned canonical JSON and the `pedigree-beta` grammar define admitted records. Unsupported fields and version combinations fail. |
| Layout | Deterministic generation, sibling order and typed-edge constraints need separate geometry evidence. Source assessment does not establish them. |
| Presentation | Font, theme, viewport, export and accessibility have separately declared runtime gates. A source-only report does not certify a rendered diagram. |

The rule map's `sourcePrecedence` array lists sources chronologically. Its
normative interpretation is **correction overrides affected 2022 material;
unchanged earlier conventions remain applicable**. It is not a claim that the
2025 correction independently restates the entire nomenclature.

Every source operation MUST retain the package's host-admission policy.
Conformance assessment and analytical projections use **`export`** admission
because their outputs disclose source values. A caller MUST authorize the
operation actually performed. A synthetic declaration MUST NOT be represented
as verified anonymisation. `validatePedigree` remains the separate API for
canonical structural/domain validity.

## Current conformance API

`assessPedigreeConformance(document, options)` assesses the current bounded
profile without rewriting source. `options.profile` defaults to
`nsgc-2025corr-source-assertions`; `options.revision` defaults to `1`.
`options.probandConditionId` explicitly names the supplied condition used for
the proband-premise check. A shading selection alone MUST NOT supply that focus.
`options.requestedCapabilities` can name at most 32 bounded capabilities, and
`options.admission` supplies the host policy where required.

Invalid canonical input, denied export admission and malformed options throw
`PedigreeConformanceError`. A well-formed request for an unimplemented profile
or revision returns an `unsupported` diagnostic; it does not silently fall back
to another profile. Structural rejection is not a notation conflict.

The report contains `profileId`, `profileRevision`, `sourceDocumentId`,
`sourceSchemaVersion`, `structuralValidity: 'valid'`, `state`, `diagnostics`,
`counts`, `clinicalTruth: 'not-assessed'`,
`renderedGeometry: 'not-assessed'` and `sourceModified: false`.
Each diagnostic contains separate `ruleId` and project `requirementId`, source
ID/edition/URL/locator, JSON Pointer `path`, `expected`, `observed`, `state`,
`severity`, `reason` and `lossAction: 'preserve-source'`. Copied values MUST NOT
allow report edits to mutate the source.

Seven diagnostic states remain distinct:

| State | Meaning in this bounded profile |
| --- | --- |
| `conformant` | The supplied assertion meets the stated check. |
| `partial` | Source meaning is retained but a declared aspect, such as geometry, needs another assessment. |
| `unsupported` | The requested capability or construct is outside this profile. |
| `ambiguous` | The supplied assertions do not determine the assessed interpretation. |
| `inapplicable` | The rule's triggering construct is absent or does not apply. |
| `violation` | A supplied assertion conflicts with the bounded requirement. |
| `not-assessed` | This operation has not evaluated that layer or property. |

The aggregate uses the first present state in this precedence:
`violation`, `unsupported`, `ambiguous`, `partial`, `not-assessed`,
`conformant`, `inapplicable`. Geometry and clinical truth always remain
unassessed by this input-only operation. Individual conformant assertions
therefore do not produce whole-standard certification. `counts` counts
diagnostics, which can repeat a rule for different people or relations; it is
not a standards-coverage denominator. Unsupported and unassessed outcomes MUST
remain in evaluation reports.

## Bounded rules and terminology

The [2022 focused revision](https://doi.org/10.1002/jgc4.1621) distinguishes
gender and assigned-sex information and updates carrier notation. The
[2025 correction](https://doi.org/10.1002/jgc4.2020) corrects gestational and
donor markings and restores the ectopic slash. The
[2008 resource](https://doi.org/10.1007/s10897-008-9169-9) supplies unchanged
earlier conventions. The rule map gives the exact atomic locators. Publisher
figure plates are not redistributed.

| Rule | Assessed assertion and boundary |
| --- | --- |
| N01 | Compare a supplied ordinary symbol with a bounded explicit gender literal; preserve both on conflict. Special reproductive-outcome glyphs are exempt from ordinary-symbol comparison. |
| N02 | Keep gender, assigned sex, symbol and omissions independent; never infer alignment or biological truth. |
| N03 | Assess a proband premise only for an explicitly selected condition. |
| N04 | Consultand status creates no finding and does not exclude affectedness. |
| N05 | Preserve selected-condition presence, absence, unknown, uncertain and unrecorded states without globally unaffected inference. |
| N06 | Keep carrier and clinical observations condition-specific; rendered patterns and legend need separate evidence. |
| N07 | G requires explicit reported non-genetic carrier status. |
| N08 | D requires explicit reported donation; intended parenthood supplies neither donation nor certainty. |
| N09 | Preserve relation kinds, hypotheses and uncertainty; social/foster graphics are project extensions and legal-parent equivalence is unsupported. |
| N10 | Preserve explicit zygosity and exact MZ membership; absent MZ connection does not establish dizygosity. |
| N11 | Keep adoption distinct from genetic parentage; placement and line geometry are separately assessed. |
| N12 | Retain outcome-specific glyph expectations, including ectopic ECT and slash, without claiming to have inspected rendering. |
| N13 | Report unsupported capabilities and unassessed rendered geometry. |
| N14 | Report clinical truth as not assessed. |

The literal gender vocabulary is `man`, `boy`, `trans man`, `woman`, `girl`,
`trans woman`, `nonbinary`, `non-binary`, `gender diverse` and `gender-diverse`,
ignoring surrounding whitespace and letter case. This bounded software
vocabulary is not a universal classification of identities. Other free text or
absent gender remains ambiguous. Explicit unknown gender is compared with the
diamond convention. Assigned sex MUST NOT determine gender. Spontaneous loss,
termination and ectopic outcomes own their special glyphs, so N01 is
inapplicable to their ordinary-symbol comparison; N12 still assesses the
supplied outcome assertion and leaves rendering unassessed.

Proband and consultand remain independent roles and may coincide. A known
absence for the supplied proband condition is a notation-premise conflict;
missing selection, unrecorded, uncertain and unknown findings are ambiguous.
No result establishes that a person is globally unaffected or clinically true.
Preserving an unknown value and being able to assess its notation premise are
different properties. Missing donor assertions similarly do not establish
donation or its absence. A combined genetic-and-gestational role is not a
non-genetic carrier.

Genetic, gestational, adoptive, foster and social relations MUST NOT be derived
from a union, symbol or sex value. The canonical schema has no distinct legal
or guardian parentage kind; the implementation MUST reject it rather than alias
it to adoption or a social relationship. This documented limitation does not
discharge the programme requirement to preserve legal relationships.

## Analytical profiles are separate from notation

| API | Profile identity | Assumption boundary |
| --- | --- | --- |
| `projectPedigreeAnalysis` | `autosomal-dag-v1`, version 1.0.0 | Explicit diploid-autosomal inheritance, unrelated non-inbred founders and unrelated unobserved missing parents; `allowLoss: true` is required. |
| `projectPedigreeForKinship2` | `explicit-diploid-autosomal-v1`, revision 1 | Explicit diploid-autosomal inheritance and unrelated non-inbred founders; missing represented nuclear parents cause abstention. |

These functions do not select a notation profile. Their source-valued outputs,
graph exclusions, scenario choices and assumptions remain explicit. They MUST
NOT be treated as aliases, scored interchangeably or pooled into a single
numerical cohort. The [interchange contract](interchange-and-admission.md)
specifies their distinct mapping and external-engine boundaries.

## Intentional deviations, exclusions and versioning

The project does not perform contextual sex/gender alignment for children,
pregnancies or relatives. It does not infer partnership from common children.
Foster/social graphics, temporal episodes, alternative hypotheses,
mixed/polyzygotic records and differentiated missingness annotations are project
extensions. Full nomenclature certification, arbitrary identity-text
translation, a frozen-embryo-storage glyph, clinical inference and patient-data
authorization remain outside this profile.

The historical profile's terminology dictionary and this explicit rule map
document bounded meanings; neither is a new formal ontology. External ontology
axioms MUST NOT silently become closed-data validation rules. Equivalence
mappings require definitions, version pins and unintended-inference tests.

The current contract uses an integer revision, not the historical profile's
semantic-version scheme. A changed rule assertion, meaning or state policy
requires a new contract revision and digest. A corrected implementation of an
unchanged assertion keeps the contract bytes and receives its own exact source
and test receipts. Old reports MUST retain their original contract identity,
implementation revision and source binding. Standards drift MUST NOT alter
stored records or historical receipts silently.

Authored positive and negative cases in `test/conformance.test.mjs` and
`test/conformance-integration.test.mjs` qualify the declared source layer.
Rule coverage must be bound to an actual executed source revision. Existing
domain, contract and hosted browser suites separately qualify glyphs, geometry
and declared environments. Their presence in source is not evidence of a pass.
Automated verification, agent review, owner assessment and clinical validation
MUST remain distinguishable.
