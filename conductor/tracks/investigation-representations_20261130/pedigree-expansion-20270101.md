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

Implementation is published in [PR #371](https://github.com/edithatogo/rcagent/pull/371).
The base advanced only in unrelated Mermaid 12 files to
`08c1b2e75975dd1f8f7154cbbd37fb6b942af1a9`; all those changes were preserved.
Initial candidate `b64c72a4d5da214ef3c58774b4703e5a68865b7e` is retained as the
first hosted attempt. Independent review found export-role and ID-loss issues,
misleading legacy legend/accessibility sentences, and a direct-render admission
ordering mismatch; these are repaired in the same PR before acceptance, with
discriminating regression cases.

The baseline passed 171 tests. The expanded local checkpoint passed 332 tests,
99.75% line / 98.47% branch / 98.73% function coverage, strict TypeScript and
12 examples rendered to 24 source-bound SVGs. The standards reviewer independently
passed nine synthetic geometry/meaning probes, separate from the package count.
The harness independently authored the expanded expectations and checked default
clinical denial, operation-specific policy and exact interchange encodings.

At that initial checkpoint, final code-review regression execution, hosted
qualification and receiving were pending. The completed local checkpoint below
supersedes that local execution state. Hosted and receiving evidence remain
separate and are not replaced by historical results.

## Final local checkpoint

After the review repairs, all **345 package tests** pass with zero failed,
cancelled, skipped or todo results. Coverage is **99.75% lines, 98.49% branches
and 98.74% functions**; original 90/85/95 thresholds are unchanged. The strict
TypeScript consumer passes. All 12 original synthetic examples render in two
themes to 24 native SVGs with no warnings.

The [local qualification receipt](./pedigree-expansion-evidence-20270101/local-qualification.json)
binds source/test/configuration hashes and the log. Its native render manifest
binds the exact rendering-source digest
`95082f46f4d668f116b277367b41a63c9f4fb4eb31234d6a4f1602dcc086b928`.
The [runtime reviewer](./pedigree-expansion-evidence-20270101/runtime/final-reviewed-receipt.md)
verified all five repairs through eight additional functional probes; the
[standards reviewer](./pedigree-expansion-evidence-20270101/pedigree-domain-review-refreshed-20270101.md)
passed 12 refreshed probes. Initial findings remain preserved. These independent
probes are separate from the 345 package-test count.
The browser inventory has 135 cases; inventory is not execution evidence.

The only post-review contract change replaces two pending source-review labels
with the completed independent-review state. The standards addendum inspects
these exact two strings and binds the final contract hash. It makes no hosted,
clinical or release claim. Hosted exact-head checks and receiving remain next.
