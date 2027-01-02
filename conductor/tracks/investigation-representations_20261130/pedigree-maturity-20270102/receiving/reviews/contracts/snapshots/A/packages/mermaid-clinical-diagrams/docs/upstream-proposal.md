# Clinical pedigree proposal for Mermaid

Part of [Mermaid #1589](https://github.com/mermaid-js/mermaid/issues/1589), with
the broader clinical/medical programme tracked in
[#8839](https://github.com/mermaid-js/mermaid/issues/8839). This is a proposal
for maintainer agreement, not a claim of first-party Mermaid acceptance.

## Existing implementation and proposed scope

The optional `@rcagent/mermaid-clinical-diagrams` package implements
`pedigree-beta` through the stateless Mermaid/core **13.0.0** plugin interface.
It accepts text or a versioned canonical JSON document, validates explicit
relationships, computes a bounded family layout and draws original SVG
primitives with a complete reading alternative. It preserves supplied clinical
observations without calculating inheritance, kinship, diagnosis or risk.

The [symbol profile](symbol-profile.md) is based on Standardized Human Pedigree
Nomenclature (2008), the 2022 revision and its 2025 correction. Its identifier
is project-owned. Source-defined notation and extensions for social/foster
relations, temporal episodes and alternative hypotheses are listed separately.
There are no copied source figures or patient records.

```text
pedigree-beta
data synthetic
id PROPOSAL
title "Synthetic pedigree proposal"
accTitle "Two parents and one child"
source S "Original synthetic report"
shade "Condition A"
person A "[Person A]" symbol=square source=S
person B "[Person B]" symbol=circle source=S
person C "[Person C]" symbol=diamond source=S
union U A B certainty=reported consanguinity=absent source=S
parent AC A -> C certainty=reported union=U source=S
parent BC B -> C certainty=reported union=U source=S
finding F C "Condition A" status=present source=S
proband C
```

This draws the supplied square and circle joined by a union, with descent to
the diamond, selected condition shading and a proband arrow. Symbol shape,
supplied sex/gender observations and genetic roles are separate fields. A
relationship, diagnosis, missing parent or normal clinical finding is never
inferred merely from shape or absence of data.

The [full grammar](pedigree-v0.md) includes multiple partners, explicit sibling
order, consanguinity, twins/multiple births, distinct genetic/adoptive/foster/
social/gestational links, reproductive events and pregnancy outcomes. It also
preserves supplied condition partitions, molecular strings, dates/ages and
alternative parentage. Canonical JSON is lossless for admitted records; the
reduced FAM and Phenopackets Pedigree adapters report field-specific losses.

## Available evidence and installation

The [production contract](../contract.json) binds 21 capability states to 15
independent requirement handlers. [Contract testing](contract-testing.md)
distinguishes source review, Node checks, hosted browser geometry and clinical
qualification. [Distribution](distribution.md) describes installation from the
actual npm tarball and the separate packed-consumer gate. The package has not
been published to npm; `private: true` guards against unintended registry
publication. Public API imports and explicit registration work from a locally
installed tarball. No Mermaid v12 compatibility is claimed.

The [interpretation exercise](clinical-interpretation-exercise.md) prepares
original synthetic SVGs, fixed questions and a blank observation form bound to
the tested source. A generated pack is not clinical validation. Default host,
CLI and example paths admit only synthetic records. Clinical admission is an
explicit calling-host policy; the package cannot confer clinical or patient-data
authority.

## Requested maintainer decisions

1. Should this remain an optional community plugin, or is a first-party clinical
   pedigree type wanted within #1589's broader family-tree scope?
2. If first-party work is wanted, which header, diagram identifier and statement
   vocabulary should be stable? The current `pedigree-beta` is proposed, not
   reserved by Mermaid.
3. Which source/provenance and explicit relationship fields should the initial
   upstream profile require, and how should clinically literal labels interact
   with Mermaid's general label features?
4. Is a separate clinical subproposal useful, or should the bounded adoption
   discussion continue in #1589?

## First-party adaptation work

The upstream
[new-diagram guide](https://github.com/mermaid-js/mermaid/blob/8816152368322bfe6c617ceeafe4269b9c83e7ee/packages/docs/community/new-diagram.md)
and [contribution guide](https://github.com/mermaid-js/mermaid/blob/8816152368322bfe6c617ceeafe4269b9c83e7ee/packages/docs/community/contributing.md)
require syntax agreement before a new type is implemented in their repository.
The current external implementation is not a completed first-party port.

| Work | Acceptance evidence |
| --- | --- |
| TypeScript diagram package and provenance | Agreed ownership/licence; upstream package boundaries and exports |
| Parser/editor and written grammar | Typed AST, symbols, definition/reference spans, recovery, grammar agreement and renderer-independent language facet |
| Context measurement, labels and themes | `ctx.measurer` and theme variables; supported configured limits and per-call isolation |
| Common Mermaid syntax and accessibility | Agreed front matter, comments, accessibility fields, source mapping and context-prefixed IDs |
| Generated registry/conformance entries | `pnpm regen`, a v13-only declaration and explicit absence of a v12 oracle |
| Upstream qualification and receiving | Public-API tests, semantic/layout/browser checks, static/structural/performance gates, changeset and maintainer review |

SVG-only output is supported by the external plugin contract; an ASCII renderer
is not a prerequisite. Existing external software tests do not substitute for
upstream's own qualification or maintainer acceptance. The separate investigation,
Bowtie, BPMN and Mermaid Conductor contributions retain their existing owners.
