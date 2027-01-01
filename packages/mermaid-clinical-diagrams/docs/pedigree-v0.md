# Pedigree contract and grammar 0.3.0

## Contract and source baseline

CM01 uses one explicit canonical relationship model for its text parser,
validator, layout, SVG renderer and interchange APIs. The text parser emits
schema 0.3.0. Existing 0.1/0.2 canonical JSON remains valid under its original
closed field contracts; new fields on a legacy version are rejected.
The contract identifier is `clinical-pedigree-contract-v0`.

The source profile `nsgc-pedigree-2008-2022-2025corr` links the
[2008 nomenclature](https://doi.org/10.1007/s10897-008-9169-9),
[2022 revision](https://doi.org/10.1002/jgc4.1621) and
[2025 correction](https://doi.org/10.1002/jgc4.2020). It is a project identifier,
not an NSGC-issued machine schema. The [symbol profile](symbol-profile.md)
documents the mapping and project extensions. Geometry and examples are original;
source figure plates are not copied or adapted.

## Source grammar

The first non-comment statement is `pedigree-beta`. Each declaration occupies
one source line. `%%` starts a comment outside quoted text. Indentation is
optional; labels use JSON strings with escaped quotes, newlines and Unicode.
Identifiers and vocabulary are unquoted. Source references use comma-separated
IDs. References may precede their declarations; unresolved or mistyped targets
fail after parsing. Repeated metadata, attributes and singleton annotations fail.

Every document declares `data synthetic` or `data clinical`. Synthetic is a
statement about supplied input, not verified anonymisation. Clinical input
requires the explicit host policy described in
[interchange and admission](interchange-and-admission.md). Source records are
classified consistently with the document, independent of declaration order.

### Core declarations

| Syntax | Meaning |
| --- | --- |
| `data synthetic` | Explicit data classification |
| `id FAMILY` | Optional document ID; default `Pedigree` |
| `title "…"` | Optional title |
| `accTitle "…"`, `accDescr "…"` | Accessible title and description |
| `source S "…"` | Supplied source identity and label; never fetched |
| `person P "…" symbol=diamond source=S` | Identified person and explicit display choice |
| `gender P reported "…" source=S` | Separate supplied gender observation |
| `sexAssignedAtBirth P reported "…" source=S` | Independent assigned-sex observation |
| `gender P unknown source=S` | Unknown observation; `not-recorded` also accepted |
| `finding F P "…" status=present source=S` | Identified finding observation |
| `union U P Q certainty=reported source=S` | Two distinct partners; no parentage inference |
| `parent R P -> C certainty=reported source=S` | Explicit genetic relationship by default |
| `parent R ? -> C certainty=unknown source=S` | Distinct unrepresented-parent slot |
| `proband P`, `consultand P` | Explicit roles; may identify the same person |
| `shade "Condition label"` | Select one exact legacy finding label |

Optional person attributes are `life=alive|deceased|unknown|not-recorded` and
`birthOrder=1` (integer 1–200). Symbols are `square`, `circle` and `diamond`;
pregnancy outcomes supply their source-defined loss glyphs separately. Finding
status is `present|absent|uncertain|unknown`. Union certainty is
`reported|uncertain|unknown`; identified parentage uses reported/uncertain and
null parentage requires unknown. Union `consanguinity=present|absent|unknown`
is supplied, never calculated. `parent union=U` associates a declared relationship
with a union containing that parent.

### Multiple births and family relationships

```text
multipleBirth B C,D zygosity=monozygotic source=S
multipleBirth T E,F,G zygosity=mixed source=S
monozygotic T E,G
adoption C status=adopted-in source=S
parent AC A -> C kind=adoptive certainty=reported source=S
parent FC F -> C kind=foster certainty=reported source=S
parent SC Q -> C kind=social certainty=reported source=S
```

`multipleBirth` supports `monozygotic`, `dizygotic`, `trizygotic`, `polyzygotic`,
`unknown` and `mixed`. Dizygotic identifies two members and trizygotic three.
Mixed groups identify disjoint monozygotic subgroups explicitly. Polyzygotic is
an explicit project extension for a larger all-distinct group. Matching shapes,
sex observations or findings never establish zygosity. A person cannot belong
to two birth events, and birth-group constraints cannot collapse ancestry into
a cycle. Birth-group identity does not invent a shared genetic parent set.

Adoption status is `adopted|adopted-in|adopted-out|unknown`. The observation can
be supplied even when adoptive-parent identities are unavailable. Foster/social
relationships retain explicit project annotations and do not become genetic
parentage. Reported adoptive parent sets determine adoptive display grouping.

### Reproduction and outcomes

```text
parent EG E -> C kind=genetic contribution=oocyte donor=true role=maternal certainty=reported source=S
parent SP A -> C kind=genetic contribution=sperm role=paternal certainty=reported source=S
parent GC G -> C kind=gestational gestationalRole=carrier certainty=reported source=S
reproduction ART "[Supplied reproductive event]" method=ivf children=C parentages=EG,SP,GC source=S
pregnancy C status=ongoing source=S
gestation C status=reported value=12 unit=weeks source=S
date C outcome status=reported value="2026-12" qualifier=approximate source=S
```

Genetic contribution is `sperm|oocyte|embryo|mitochondrial|unspecified`.
`donor=true|false` and `role=paternal|maternal|unspecified` belong to an explicit
genetic relationship. No donor or parental role is inferred from a symbol or
union. Gestational role is `carrier|genetic-and-gestational|unknown`; a carrier's
absence of genetic contribution must be explicit. Separate genetic and
gestational records represent an individual with both roles.

Reproductive methods are `ivf|icsi|insemination|embryo-transfer|mitochondrial-donation|other|unknown`.
Events reference child identities and optional existing parentage IDs. They never
create people, parentage or partnerships. Pregnancy outcome is
`ongoing|live-birth|stillbirth|spontaneous-loss|termination|ectopic|unknown` and
belongs to the same fetus/child identity, rather than an automatically duplicated
person. Ectopic location does not itself establish viability.

### Findings, molecular results and display selection

```text
condition C1 "[Condition A]" source=S
condition C2 "[Condition B]" source=S
shadeConditions C1,C2
finding F1 P "[Supplied finding]" status=absent condition=C1 carrier=carrier clinical=asymptomatic source=S
molecular M1 P "[Supplied molecular result]" status=reported gene="GENE1" variant="c.1A>G" zygosity="heterozygous" interpretation="[Supplied interpretation]" condition=C1 source=S
```

Up to four explicitly ordered condition IDs may be selected. `shadeConditions`
and legacy `shade` are mutually exclusive. Each person can have only one finding
matching a selected condition. All unselected findings remain in the reading
alternative. Carrier status is `carrier|non-carrier|unknown|not-tested` and
clinical status is `symptomatic|asymptomatic|presymptomatic|unknown|not-assessed`.
They are separate supplied observations; genotype does not imply either one.
Molecular result status is `reported|unknown|not-recorded`; gene, variant,
zygosity and interpretation are bounded literal strings, not computed results.

### Dates, ages, evaluations and relationship history

```text
evaluated P status=evaluated source=S
aggregate GROUP count=n source=S
age P status=reported value=6 unit=years qualifier=approximate source=S
date P birth status=reported value="2020-01-02" source=S
date P ageAsOf status=reported value="2026-12-31" source=S
termination U status=separated source=S
date U termination status=reported value="2024" source=S
episode EP U "[Earlier relationship episode]" source=S
date EP start status=reported value="2000-04" source=S
date EP end status=unknown source=S
reproductiveStatus U status=infertility source=S
```

Evaluation status is `evaluated|not-evaluated|unknown`. Aggregate counts are
integers 2–1,000,000 or supplied `n` for an unspecified count; an aggregate cannot
stand for an identified partner, parent, proband, consultand or multiple-birth
member. Affected/symptomatic individuals cannot be silently collapsed into it.

Date fields are person `birth|death|ageAsOf|outcome`, episode `start|end`, and
union `termination`. Reported dates have quoted `YYYY`, `YYYY-MM` or `YYYY-MM-DD`
values and optional `exact|approximate|before|after` qualifier. Calendar values
are checked; partial or approximate observations are not assigned invented dates.
Age/gestation use supplied numeric values and `years|months|weeks|days`, with
optional `exact|approximate|at-least|at-most` qualifiers. Unknown/not-recorded
observations cannot contain asserted values. Dates and ages are never derived
from the execution date. Ordering is rejected only where exact supplied date
intervals establish a contradiction.

Termination status is `separated|divorced|ended`; every union may retain multiple
sourced episodes. Reproductive status is `no-children|infertility|unknown` on a
person or union. These are supplied history observations, not a calculation from
the visible children or a universal prohibition on previous/adoptive children.

### Alternative hypotheses

```text
hypothesis H "[Alternative parentage scenario]" source=S
parent R A -> C kind=genetic hypothesis=H certainty=uncertain source=S
```

The base relationship graph and each base-plus-one-hypothesis graph must be
acyclic. Mutually exclusive alternatives are not combined into established
ancestry. Their edges remain visibly labelled candidate relationships and do not
set the base generation ranks. No inference chooses a hypothesis or fills a
missing parent slot.

## Canonical validation and layout

All objects are closed. IDs are globally unique across document, sources,
people, unions, relationships, findings, conditions, episodes, molecular results,
birth groups, reproductive events and hypotheses. References are typed and must
resolve. IDs start with a letter and contain at most 64 letters, digits,
underscores or hyphens. Labels allow at most 512 Unicode code points. XML-invalid
controls and lone surrogates are rejected; international text and supplied line
breaks are preserved.

0.1 retains its original model. The 0.2 display fields are not accepted on 0.1.
All expanded fields and clinical classification require 0.3. The validator never
changes source data or silently migrates a version. Directed cycles are invalid;
consanguineous reconnection need not be a directed cycle. Legacy versions retain
the two-parent-slot limit; 0.3 permits explicitly typed additional contributions
within the overall relationship bound.

A union creates no child. Shared genetic descent requires complete explicit
parentage with consistent union associations. Null slots, partial parents,
different unions and alternatives do not manufacture a second parent. Supplied
sibling order applies within explicit genetic or reported adoptive parent sets.
Missing order remains disclosed. Layout aligns compatible generations, routes
intergenerational links and reserves space for long labels and all reading rows.

## Runtime, admission and bounds

The package exports native registration and direct parsing/validation/layout/SVG,
canonical JSON and reduced interchange APIs with strict TypeScript declarations.
Clinical operations use the explicit per-operation host policy; all default
paths reject them. The SVG embeds the complete canonical source, so admission
applies equally to visible text, accessibility and metadata. The standalone host
rejects frontmatter/configuration directives and checks generated SVG with the
pinned runtime. It permits no linked artwork, active content or network retrieval.

| Boundary | Maximum |
| --- | ---: |
| People / unions / sources | 200 each |
| Parentage records | 400 |
| Conditions / hypotheses | 32 each |
| Selected condition partitions | 4 |
| Multiple-birth groups | 100 |
| Reproductive events | 200 |
| Findings / molecular results per person | 32 each |
| Episodes per union | 32 |
| Source references per record | 16 |
| Text parser input | 100,000 UTF-16 code units |
| Source lines / one line | 1,200 / 8,192 UTF-16 code units |
| Standalone source envelope | 262,144 UTF-8 bytes |
| Decoded canonical rendering input | 1,048,576 UTF-16 code units |
| Canonical JSON interchange | 1,048,576 emitted UTF-8 bytes |

Bounds fail rather than truncating records. The package does not calculate
inheritance, kinship, diagnoses or clinical risks; retrieve EHR/source records;
implement full genotype-bearing PED/MAP or full Phenopacket exchange; or invent
an NSGC frozen-embryo-storage glyph. Clinical validity, operational acceptance,
registry release and source truth are separate from completed diagram software.

## Acceptance evidence

Legacy fixture oracles remain separate from expanded independent semantics,
parser/model, interchange/admission and native/browser tests. The hosted suite
uses zero retries and measures actual glyphs, relationship geometry, bounds,
labels and reading output in both themes and all configured viewports. Source
and output identities are recorded by the existing example-render harness.
The current Conductor receipt identifies actual results and receiving commits;
this command/feature description alone does not claim a passed run.
