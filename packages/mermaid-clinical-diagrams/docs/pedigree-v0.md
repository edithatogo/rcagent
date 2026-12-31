# Pedigree domain contract 0.1.0

## Purpose and source baseline

CM01 gives a future pedigree plugin explicit person, union and parentage
identities. It establishes a bounded, synthetic structural model before any
symbol rendering, clinical calculation or Mermaid integration is attempted.

The source baseline is the National Society of Genetic Counselors' pedigree
nomenclature resource [2008, DOI 10.1007/s10897-008-9169-9](https://doi.org/10.1007/s10897-008-9169-9),
its [2022 revision, DOI 10.1002/jgc4.1621](https://doi.org/10.1002/jgc4.1621), and
the [21 March 2025 correction, DOI 10.1002/jgc4.2020](https://doi.org/10.1002/jgc4.2020).
The project-owned identifier is `nsgc-pedigree-2008-2022-2025corr`.

These are professional nomenclature resources, not software qualification or
operational authority. The JSON schema, diagnostic codes and bounds below are
project design decisions. Their validity is not claimed by the cited sources.
The correction remains part of the baseline for subsequent reproductive-symbol
mapping; reproductive details are explicitly outside this increment. The
resources are linked only. All records and tests here are original synthetic
material; no figures are reproduced or adapted.

## Data model

The [machine-readable schema](../schema/pedigree.schema.json) defines closed
objects. Unknown fields and unknown version/profile values fail. The
[validator](../src/pedigree.mjs) adds cross-record semantics. The schema alone
does not validate references, ancestry or observation-state consistency.

| Entity or field | Meaning in this contract |
| --- | --- |
| Root `id`, `schemaVersion`, `kind`, `notationProfile` | Stable document identity and exact contract selection |
| `dataClassification` | Must declare `synthetic`; this does not verify the declaration |
| `sources` | Local synthetic source identities and labels; no source is fetched or independently verified |
| `persons[].id` | Stable person identity, independent of label, display symbol and clinical findings |
| `displaySymbol` | Supplied geometric choice: square, circle or diamond; no sex, gender, diagnosis or reproductive role is inferred |
| `gender`, `sexAssignedAtBirth` | Separate optional observations with `reported`, `unknown` or `not-recorded` status and source references |
| Observation `value` | Required only when `reported`; prohibited for `unknown` and `not-recorded`. Values remain supplied text |
| `lifeStatus` | Optional supplied `alive`, `deceased`, `unknown` or `not-recorded`; absence supplies no status |
| `findings` | Explicit labelled observations with `present`, `absent`, `uncertain` or `unknown` state and their own source references |
| `probandId` | Optional explicit reference to one declared person; no proband is chosen automatically |
| `unions` | Explicit pair of distinct person IDs with supplied relationship certainty. Membership does not declare marriage, genetic parentage or reproductive roles |
| Union `consanguinity` | Optional sourced `present`, `absent` or `unknown` declaration; never calculated from ancestry |
| `parentages` | Explicit directed genetic parent-to-child records, each with its own ID, certainty and source references |
| Parentage `unionId` | Optional explicit grouping into a union; the named parent must be a member. Other union members do not become parents automatically |
| Parentage `parentId: null` | One explicitly unidentified genetic-parent slot. Its certainty must be `unknown` and it cannot name a union |

Unions and parentage are separate because a partnership does not establish a
genetic relationship. Neither member ordering nor a display shape creates a
maternal, paternal, egg-contribution or gestational role. A later renderer must
implement and qualify its own standards mapping; the current validator cannot
declare a symbol assignment clinically conformant.

IDs use a single namespace across the root, sources, persons, unions,
parentages and findings. Each ID starts with a letter and contains only
letters, digits, underscores or hyphens, with at most 64 characters. Labels may
contain Unicode and are preserved as text. Titles and labels are at most 512
Unicode code points. A renderer must apply its own output-encoding contract.

## Relationships, uncertainty and topology

The v0 supported subset has at most two declared genetic-parent slots per
child. A person can participate in multiple unions. Consanguineous ancestry
may reconnect across branches. The cousin-union fixture demonstrates that
such a graph remains admissible when its directed parentage is acyclic.

A supplied known parent ID has certainty `reported` or `uncertain`. Neither
state means the package independently verified the relationship. A null parent
ID with certainty `unknown` records an unidentified parent without inventing a
person or union membership. Distinct null-parent rows retain distinct IDs and
are not merged. An omitted relationship remains omitted; it is not filled with
an inferred unknown-parent record.

All explicit identified parentage links, including uncertain links, participate
in the directed ancestry check. A direct self-parent or a longer directed
ancestor cycle fails. Undirected graph cycles are not the test: they can occur
in valid reconnecting family ancestry. Identical known parent-child links are
rejected even when their row IDs differ. Separate source references should
support the same relationship instead of duplicating it.

An optional `unionId` must refer to a declared union. Its parent must be a
member, and the attributed child cannot be a member of that union. These are
v0 grouping rules, not an inference that every union has children or that every
union member contributed genetically.

The graph check does not calculate kinship, detect whether a supplied
consanguinity statement is true, infer inheritance patterns, fill phenotypes,
infer carrier states or calculate reproductive risks. It does not resolve
contradictory evidence into a clinical conclusion.

## Bounds and unsupported features

The fixed maximums are 200 persons, 200 unions, 400 parentage rows, 200 sources,
32 findings per person and 16 source references per statement. These are
engineering limits for the initial contract, not clinical limits on a family.
Exceeding a bound fails explicitly. There is no truncation or silent coercion.

The following require a later version and are explicitly not implemented:

- Twins, zygosity and multiple-birth grouping.
- Adoption, fostering, social parentage and psychosocial genogram relationships.
- Assisted reproduction, donor gametes, egg contribution and gestational carriage.
- Pregnancy, pregnancy loss and ectopic-pregnancy annotations.
- More than two genetic-parent slots, alternative parentage hypotheses and
  time-varying union episodes.
- Carrier-specific symbols, molecular variants and genotype-specific notation.
- Date, age, birth-order and generation-layout rules.
- Standards-qualified symbol placement, legend generation and reading alternatives.
- Mermaid text grammar, editor support, layout, SVG/terminal rendering and registration.
- Clinical inference, risk calculations, EHR ingestion and clinical-data admission.

Unsupported fields or relationship kinds fail rather than being reinterpreted
as genetic parentage. Deferring a construct does not assert that the construct
is medically invalid. In particular, this subset is not a complete pedigree
or genogram notation implementation.

## Independent fixtures and checks

The [fixture expectation manifest](../test/fixtures/expectations.json) contains
manually authored valid/invalid outcomes and exact diagnostic paths. Its
documents are supplied independently of the validator's output.

| Fixture | Expected behaviour |
| --- | --- |
| Basic family | Accept supplied identity observations and an uncertain finding without inference |
| Multiple unions | Accept the same person in two unions with explicit children and uncertain links |
| Consanguinity | Accept cousin ancestry reconnecting through shared grandparents; no directed ancestry cycle |
| Explicit unknowns | Preserve uncertain identified parentage and a distinct unknown-parent slot |
| Unknown reference | Reject the absent parent identity |
| Duplicate ID | Reject distinct records that share a person ID |
| Directed cycle | Reject a person becoming their own ancestor, including an uncertain link |
| Unknown fields | Reject both an unsupported carrier field and renderer configuration |

Tests also exercise wrong-type references, union-parent mismatches, missing and
contradictory observation values, self-parentage, duplicate edges, a third
parent slot, resource limits, unsupported reproductive/social fields,
cross-record ID collisions, deterministic diagnostics and input immutability.
The schema-vocabulary test fails if a new structural keyword is added without
support in the fixed checker. That checker is not a general JSON Schema engine.

## Acceptance boundary and next step

Successful tests establish behaviour on these synthetic contracts. They do not
prove clinical standard conformance, source truth, privacy, readable geometry,
accessibility, Mermaid compatibility, hosted receiving or operational approval.
The next step is a reviewed source-to-symbol rule table and layout contract
against the full 2008/2022/2025 source baseline, followed by actual Mermaid 13
integration and visual/semantic qualification. Those gates remain open.
