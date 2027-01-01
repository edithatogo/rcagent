# Pedigree implementation completion

## Authority and baseline

The owner requested completion of the remaining pedigree implementation on
1 January 2027 (Australia/Brisbane client date), after distinguishing the received
0.2 subset from the unimplemented CM01.5 scope. This increment implements CM01.5
in the existing optional clinical package. It preserves the received PR #355
software and PR #358 records as historical evidence.

Initial master: `8d0af5f510376e99183b9f4a7f4f26e8b071bd13`. No open pedigree
implementation PR was present at preflight; the unrelated CodeQL repair PR #369
retains its separate files. The workspace submodule, Python policy, existing
twelve-type Mermaid 12 package and other clinical programme leaves are separate.

## Contract and ownership

Schema 0.3 adds explicit multiple births and monozygotic subgroups; genetic,
adoptive, foster, social and gestational relationships; reproductive events and
outcomes; carrier/clinical observations and condition partitions; molecular
annotations; evaluated individuals and group counts; ended relationships,
no-children and infertility annotations; dates, ages and relationship episodes;
and alternative parentage hypotheses. Legacy schema 0.1/0.2 acceptance remains
versioned. None of these observations is inferred from a symbol or another field.

The parser/model owner owns grammar, validation, schema, public types and their
focused tests. The root integrator owns layout, original SVG geometry, optional
interchange, package integration and shared Conductor/GitHub records. Independent
standards and harness reviewers retain separate expected semantics. At most two
implementation lanes write non-overlapping files; the root is the sole publisher.

## Standards and acceptance

The source hierarchy remains NSGC 2008, revised in 2022 and corrected in 2025.
The corrected gestational-carrier marker is G; carrier-state presentation uses
explicit condition/result partitions, and ectopic-pregnancy notation includes
the corrected slash. Original SVG primitives implement conventional notation;
source figure plates are not copied or adapted. Foster/social links and temporal
episodes are labelled project extensions.

Acceptance requires independently authored positive/negative contracts, native
Mermaid 13 parse/render, canonical-model preservation, strict public types,
loss reporting for reduced interchange formats, and actual hosted browser
measurements across themes, narrow views and CSS zoom. Existing coverage floors,
browser retries and source-bound evidence requirements remain unchanged.

All fixtures and examples are synthetic. Implementation of an admission interface
does not authorise actual clinical-data use or establish clinical validation.
No inheritance/risk calculation, registry publication or clinical deployment is
part of drawing-plugin completion. Such operations retain their own authority.

## State

Implementation in progress. Baseline package tests: 171 passed, zero failures,
skips or todos on Node 24.24.0 after the committed locked install. Expanded source
qualification, independent review, hosted checks and protected receiving are
pending; historical results are not substituted for these gates.
