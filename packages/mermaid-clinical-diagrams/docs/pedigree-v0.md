# Pedigree contract and grammar 0.2.0

## Purpose and source baseline

CM01 implements an optional **native Mermaid 13.0.0 plugin** for a bounded
clinical pedigree representation. Its readable grammar, canonical JSON model,
validator, layout and SVG renderer share one explicit relationship contract.
The plugin preserves original 0.1.0 model inputs and emits 0.2.0 from its text
parser. The contract identifier remains `clinical-pedigree-contract-v0`.

The source baseline is the National Society of Genetic Counselors' pedigree
nomenclature resource [2008, DOI 10.1007/s10897-008-9169-9](https://doi.org/10.1007/s10897-008-9169-9),
its [2022 revision, DOI 10.1002/jgc4.1621](https://doi.org/10.1002/jgc4.1621), and
the [21 March 2025 correction, DOI 10.1002/jgc4.2020](https://doi.org/10.1002/jgc4.2020).
The project-owned source-profile identifier is
`nsgc-pedigree-2008-2022-2025corr`; it is not an NSGC-issued identifier.

The [symbol profile](symbol-profile.md) records the supported mapping and its
independent expectations. These professional resources do not certify the
software or authorise clinical use. The schema, diagnostic codes, uncertainty
markers and engineering bounds are project design decisions. Sources are linked
only; no publisher figure is reproduced or adapted. The geometry, examples and
fixtures are original synthetic work. The 2025 correction remains part of the
baseline even though reproductive annotations are outside this release subset.

## Grammar

The first non-comment statement is `pedigree-beta`. Each declaration occupies
one source line. `%%` begins a comment outside a quoted string. Indentation is
optional. Labels use JSON strings, including escaped quotes, backslashes,
newlines and Unicode. Vocabulary and identifiers are unquoted.

Every document explicitly declares `data synthetic`. The parser supplies the
fixed schema/profile identifiers, but it does not invent source references,
relationship certainty, observations or clinical findings. A declaration is an
admission statement, not a verification that the content is synthetic.

| Declaration | Meaning |
| --- | --- |
| `data synthetic` | Required explicit input classification |
| `id FAMILY` | Optional document ID; defaults to `Pedigree` |
| `title "…"` | Optional title; defaults to `Synthetic pedigree` |
| `accTitle "…"` | Optional accessible title |
| `accDescr "…"` | Optional description shown in the header and reading output |
| `source S "…"` | Declare a local synthetic source |
| `person P "…" symbol=diamond source=S` | Declare person identity, label, supplied glyph and source references |
| `gender P reported "…" source=S` | Supply a gender observation without changing the display glyph |
| `sexAssignedAtBirth P reported "…" source=S` | Supply an independent assigned-sex observation |
| `gender P unknown source=S` | Supply an unknown observation; `not-recorded` is also supported |
| `finding F P "…" status=present source=S` | Supply an independently identified finding |
| `union U P Q certainty=reported source=S` | Declare two distinct union members without inferring parentage |
| `parent R P -> C certainty=reported source=S` | Explicit identified genetic parentage |
| `parent R ? -> C certainty=unknown source=S` | A distinct unidentified genetic-parent slot |
| `proband P` | Assign the proband role explicitly |
| `consultand P` | Assign the consultand role explicitly |
| `shade "Condition label"` | Select one exact finding label for display shading |

`title`, `accTitle`, `accDescr` and `shade` also accept a colon between keyword
and quoted string. Repeated metadata declarations fail. All source references
can be comma-separated, for example `source=S1,S2`. Every referenced source must
be declared. Declarations and references may be interleaved; a missing referenced
person, source or union fails after parsing.

| Declaration | Optional attributes | Accepted values |
| --- | --- | --- |
| `person` | `life`, `birthOrder` | `alive`, `deceased`, `unknown`, `not-recorded`; supplied integer rank 1–200 |
| `union` | `consanguinity` | `present`, `absent`, `unknown` |
| `parent` | `union` | An explicit union identifier |

Person `symbol` is `square`, `circle` or `diamond`. Finding `status` is `present`,
`absent`, `uncertain` or `unknown`. Union `certainty` is `reported`, `uncertain`
or `unknown`; identified parentage accepts `reported` or `uncertain`, while an
unidentified parent requires `unknown`. Every `certainty`, `status`, `symbol`
and `source` required by the declaration is supplied explicitly.

Unknown commands, unsupported attributes, repeated attributes, missing values,
invalid quoted strings and malformed references fail. There are no layout,
style, script, click, URL-fetch or configuration declarations. Twins, adoptive
relationships and reproductive events do not fall back to genetic parentage.

The [production example](../examples/basic.mmd) demonstrates every supported
observation and role declaration. Additional examples cover
[multiple unions](../examples/multiple-unions.mmd),
[consanguinity](../examples/consanguinity.mmd),
[unknown parents](../examples/unknown-parent.mmd) and
[long labels](../examples/long-labels.mmd).

## Canonical model and compatibility

The [JSON schema](../schema/pedigree.schema.json) uses closed objects. The
[validator](../src/pedigree.mjs) additionally checks typed references, global
identity uniqueness, observation consistency and directed ancestry. Structural
schema validity alone does not establish those cross-record properties.

| Entity or field | Meaning |
| --- | --- |
| Root `id`, `schemaVersion`, `kind`, `notationProfile` | Stable document identity and explicit contract selection |
| `dataClassification` | Must be `synthetic`; arbitrary content is not verified or anonymised |
| `sources` | Local synthetic source identities and labels; no source is fetched |
| `persons[].id` | Stable identity independent of label, display symbol and findings |
| `displaySymbol` | Explicit square/circle/diamond choice; no identity or reproductive role is inferred |
| `gender`, `sexAssignedAtBirth` | Separate optional observations with their own state, value and source references |
| Observation `value` | Required for `reported`; prohibited for `unknown` and `not-recorded` |
| `lifeStatus` | Optional supplied state; absence does not assert living status |
| `findings` | Labelled observations with independent IDs, state and source references |
| `probandId`, `consultandId` | Explicit references; the roles can refer to the same person |
| Person `birthOrder` | Supplied relative rank within a complete explicit genetic sibship; no date or age is inferred |
| `unions` | Explicit pair of people with supplied certainty; no marriage or parentage inference |
| Union `consanguinity` | Optional sourced observation, never calculated from the ancestry graph |
| `parentages` | Directed genetic relationships, each with identity, certainty and source references |
| Parentage `unionId` | Optional association with a declared union whose members include that parent |
| Parentage `parentId: null` | One unidentified parent slot; distinct rows remain distinct slots |
| `shadingFinding` | Exact selected finding label; duplicate matching findings within a person are ambiguous and rejected |
| `accessibilityTitle`, `description` | Optional supplied metadata, preserved as text |

Schema 0.1.0 continues to accept its original fields. The 0.2.0-only fields are
`consultandId`, `shadingFinding`, `accessibilityTitle`, `description` and person
`birthOrder`. The validator rejects these fields on a document still declaring
0.1.0. It does not mutate, migrate or normalise the input. The parser produces
0.2.0 directly; changing a valid legacy object's version to 0.2.0 is an explicit
caller action when new fields are added.

IDs share one namespace across the root, sources, persons, unions, parentages
and findings. IDs begin with a letter, contain only letters, digits, underscores
or hyphens, and are at most 64 characters. Titles and labels are at most 512
Unicode code points. Text must contain XML 1.0-compatible characters; valid
international text, tabs and escaped line breaks are retained. Invalid controls
and lone surrogates fail rather than being silently dropped during rendering.

The JSON API accepts already-decoded data. It cannot detect duplicate property
names discarded by an external JSON decoder. The supplied `.mmd` parser checks
its own duplicate declarations and attributes before constructing the model.

## Relationships, ordering and missingness

The supported subset has at most two declared genetic-parent slots per child.
That is an implementation boundary, not a universal biological assertion.
Multiple unions and consanguineous reconnection are permitted. An omitted
relationship remains omitted, and no implicit second parent is created.

All identified parentage, including uncertain relationships, participates in the
directed ancestry check. Self-parentage and longer directed ancestor cycles
fail. Valid family reconnections can have undirected cycles and remain accepted.
The same identified parent-child edge cannot be repeated under different IDs;
multiple source references can support its single explicit record.

A parentage `unionId` must name an existing union containing its specified parent.
The child cannot also be a member of that union. A shared union descent junction
is appropriate only when both explicit parents are members of the same supplied
union and both parentage records identify it. Partial parentage, different union
associations and unknown slots retain their individual origins. The renderer
never manufactures another partnership or another member's genetic contribution.

Generation rows are a layout of supplied ancestry. They are not dates, ages or
an assertion that partners have the same age. The layout aligns partners when
ancestry permits it and routes intergenerational associations explicitly.

Supplied birth order constrains relative horizontal order within the same
complete set of two identified genetic parents. Duplicate ranks within that set
fail. Half siblings, unknown-parent slots and a shared union alone do not
establish that complete set, so their ranks are not required to be globally
unique. An unspecified rank is disclosed; declaration order is not presented as
known birth chronology.

A selected finding controls fill independently of symbol choice and roles.
`present` is filled; absent, uncertain, unknown and not-recorded states remain
separate in markers, visible labels and the legend. A finding for a different
condition cannot fill the selected condition. With no selected finding, open
symbols make no unaffected-status claim.

The full reading alternative retains all supplied findings, identity
observations, source references, parentage certainty, unknown slots and union
associations. The SVG also embeds the canonical source model and profile
identity. Exported SVG is therefore subject to the same synthetic-data boundary
as the source, including hidden metadata and accessibility text.

## Runtime and output

The public APIs are exported from [src/index.mjs](../src/index.mjs):

- `parsePedigree(text)` returns canonical 0.2.0 data or a `PedigreeSyntaxError`.
- `validatePedigree(document)` returns deterministic JSON-pointer diagnostics.
- `layoutPedigree(document)` returns plain serialisable geometry after validation.
- `renderPedigree(document, { theme, id })` returns SVG using the runtime's checked writer.
- `registerClinicalDiagrams(mermaid)` registers the optional native v13 plugin.
- `renderStandalonePedigree(mermaid, id, source, theme)` applies the supplied
  host policy and calls actual `mermaid.parse` and `mermaid.render`.

The native v13 plugin separates parse, layout and render and has no shared
mutable diagram database. Its retained models and interleaved renders can be
checked independently. The old v12 database contract is not used or claimed as
v13 compatibility evidence.

The supplied themes are `default` and `dark`. The standalone host rejects YAML
frontmatter and configuration directives before runtime preprocessing, validates
SVG IDs and inspects generated output through the exact runtime's inert SVG
checker. It permits no linked images, links, animation or external artwork. Raw
plugin registration leaves host configuration policy with the embedding host.
The CLI refuses to overwrite existing files.

## Bounds and unsupported features

| Boundary | Maximum |
| --- | ---: |
| People | 200 |
| Unions | 200 |
| Parentage records | 400 |
| Sources | 200 |
| Findings per person | 32 |
| Source references per statement | 16 |
| Text source | 100,000 UTF-16 code units |
| Source lines | 1,200 |
| One source line | 8,192 UTF-16 code units |
| Canonical JSON rendering input | 1,048,576 UTF-16 code units after JSON serialisation |

The limits fail explicitly; the implementation does not truncate records. The
following require later source-linked contracts and acceptance cases:

- Twins, zygosity and multiple-birth grouping.
- Adoption, fostering, social parentage and psychosocial genograms.
- Assisted reproduction, donor gametes, egg contribution and gestational carriage.
- Pregnancy, pregnancy loss and ectopic-pregnancy annotations.
- More than two genetic-parent slots, alternative parentage hypotheses and
  time-varying union episodes.
- Specialised carrier, presymptomatic, molecular and genotype notation.
- Date and age semantics, inheritance, kinship and risk calculations.
- Clinical data admission, EHR ingestion and lossless PED/Phenopackets interchange.
- Full NSGC nomenclature conformance and clinical or operational qualification.

Deferring a construct does not declare it medically invalid. Unsupported input
fails instead of being drawn as an ordinary genetic family.

## Verification and acceptance

The original [fixture manifest](../test/fixtures/expectations.json) retains its
0.1.0 positive and negative cases. The
[independent domain cases](../test/domain-cases.mjs) separately specify expected
roles, relationships, ordering, shading and unsupported fields without deriving
those expectations from implementation output. Parser tests exercise exact
models, interleaved references, unknown slots, errors, duplicate declarations,
Unicode, resource limits and independent repeated parsing.

The package adds actual Mermaid 13 parse/render and retained-model checks, an
export CLI, SVG semantic and geometry assertions, and a hosted browser matrix.
Source inventory, local execution, hosted rendering, reviewed receiving and
clinical qualification are different acceptance layers. Refer to the exact
Conductor receipt and workflow run for executed results; these commands and
source files alone do not prove a hosted pass.

An end-to-end documented software subset can be complete while later notation
extensions remain unsupported. Neither green engineering checks nor familiar
symbols establish full professional-standard conformance, source truth,
clinical validity or approval for real clinical records.
