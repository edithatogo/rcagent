# Pedigree application profile 1.0.0

This is a project-owned, versioned application specification. **MUST**, **MUST
NOT** and **SHOULD** below describe this software profile, not an endorsement by
NSGC, GA4GH or HL7. Its canonical data schema remains **0.3.0**, including the
original closed contracts for 0.1.0 and 0.2.0. Profile version and implementation
version are independent.

The machine-readable [profile](../qualification/notation-profile-v1.json)
identifies each bounded assertion requirement, its exact source and locator,
diagnostic vocabulary, exclusions and intentional deviations. The canonical
[grammar and schema contract](pedigree-v0.md), [symbol profile](symbol-profile.md)
and [interchange contract](interchange-and-admission.md) remain normative within
their declared scopes.

## Five separate layers

| Layer | Contract |
| --- | --- |
| Clinical semantics | Supplied people, observations, typed relationships, provenance and uncertainty remain distinct. Software does not certify their truth. |
| Notation | The 2025 corrections override applicable 2022 content; the 2008 resource remains the basis for unchanged conventions. A conflict produces a diagnostic. |
| Syntax | The versioned canonical JSON and `pedigree-beta` grammar define admitted records. Unsupported fields and version combinations fail. |
| Layout | Deterministic generation, sibling ordering and typed-edge constraints require separate geometry evidence. A successful source check cannot establish these. |
| Presentation | Font, theme, viewport, export and accessibility have separately declared runtime gates. A source-only report does not certify a rendered diagram. |

Every source operation MUST retain the package's host-admission policy.
Conformance assessment uses `validate`; analytical projection uses `export`.
The caller MUST supply clinical admission for the operation actually performed.
A synthetic declaration MUST NOT be represented as verified anonymisation.

## Conformance profiles

`source-preserving-canonical-v1` checks the existing structural/domain contract
without changing source. A conformant result means that the document is valid
for its exact schema and admitted operation. It makes no notation or clinical
truth claim.

`nsgc-2025corr-assertions-v1` adds bounded, nondestructive assertion diagnostics.
It does not claim full NSGC conformity. The current assessor always identifies
rendered geometry as not assessed, so an otherwise satisfactory source report is
partial at this wider profile. The separately executed renderer/browser gates
remain necessary.

Use `assessPedigreeConformance(document, options)` after installing a version
that exports that API. `options.profile` selects one of the two exact identifiers.
`options.probandConditionId` explicitly identifies the clinical focus used for
the proband-premise check; a shading selection alone MUST NOT supply that focus.
The result contains `structuralValid`, `status`, `results`, `counts`,
`validationDiagnostics`, and `notAssessed`. No record is rewritten.

Each result MUST include profile ID/version, requirement ID, source locator,
JSON pointer, expected/observed values, state, severity, reason and loss action.
The states are `conformant`, `partial`, `unsupported`, `ambiguous`, `inapplicable`,
`violation`, and `not-assessed`. Unsupported and unassessed cases MUST remain in
the denominator. A violation takes precedence in the aggregate; unresolved
results produce `partial`.

## Bounded source-derived rules

The [2022 resource](https://doi.org/10.1002/jgc4.1621), Box 1 and sections 4.1,
4.2 and 4.5, distinguishes identity and assigned-sex information and updates
carrier notation. The [2025 correction](https://doi.org/10.1002/jgc4.2020)
clarifies non-genetic carriage and donor markings and restores the ectopic slash.
The [2008 resource](https://doi.org/10.1007/s10897-008-9169-9) remains the earlier
source for unchanged conventions. The machine profile gives atomic locators;
source figures are not redistributed.

The assessor recognises only the explicit gender values `man`, `boy`, `trans man`,
`woman`, `girl`, `trans woman`, `nonbinary`, `non-binary`, and `gender diverse`,
ignoring surrounding whitespace and letter case. These are a bounded software
vocabulary, not a universal classification of identities. Other free text is
preserved and marked not assessed. Assigned sex MUST NOT determine identity.
A supplied conflicting symbol MUST be retained with a notation violation.

Proband and consultand MUST remain independent roles and may coincide. A known
absence for the explicitly supplied proband condition is a notation-premise
conflict; missing, uncertain and unknown findings are ambiguous. This check MUST
NOT assert that a person is globally unaffected or that the source is clinically
true. Selected findings retain condition-specific presence, absence, uncertainty,
unknown and not-recorded states. Carrier and manifestation observations MUST
remain separate.

Typed genetic, gestational, adoptive, foster and social relations MUST NOT be
derived from a union, symbol or sex value. Reported non-genetic carriage is a
distinct assertion from a combined genetic/gestational role. Intended parenthood
MUST NOT create donation. The current canonical schema has no separate legal or
guardian parentage kind; the implementation MUST reject that kind rather than
alias it to adoption or a social relationship. Parentage hypotheses retain their
source, uncertainty and scenario identity.

## Intentional deviations and unsupported scope

The project does not perform the sex/gender alignment assumption discussed for
some children, pregnancies and relatives in NSGC 2022 Box 1. It requires supplied
observations and preserves missingness. Foster/social edges, temporal episodes,
alternative parentage, mixed/polyzygotic records, and the differentiated
missingness annotations are project extensions, not new NSGC symbols.

All constructs admitted by schema 0.3.0 remain source-preservable. An extension
can therefore conform to the canonical profile while being unsupported in the
bounded NSGC assertion profile. Complete nomenclature certification, arbitrary
identity-text translation, a frozen-embryo-storage glyph, inheritance/risk or
diagnostic inference, and patient-data authorisation are outside this profile.

The profile's small terminology dictionary documents the implemented meanings.
It is not a new formal ontology. No external ontology's open-world axioms are
silently imported as closed-data validation rules. Future equivalence mappings
require explicit definitions, version pins and unintended-inference tests.

## Versioning and evidence

A change to the meaning of an existing requirement needs a new major profile
version. An additive optional rule needs a minor version; a wording correction
that preserves behaviour needs a patch version. Old reports MUST retain their
original profile and source identities. Standards drift MUST NOT silently alter
stored records or invalidate historical receipts.

The independent expected cases live in `test/conformance.test.mjs`; they are not
generated from the profile being tested. The existing domain, contract and
browser suites continue to qualify actual glyphs and geometry. Source assessment,
automated rendering, agent review, owner review, and clinical validation MUST
remain distinguishable in reports.
