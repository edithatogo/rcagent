# AcciMap implementation continuation — 20 December 2026

## Authority and baseline

The owner requested completion of outstanding AM04–AM06 implementation and
qualification, followed by reviewed PRs for the existing integration agents.
This lane may publish implementation PRs. It must not merge, release, prune
branches or change repository protections.

Baseline: `d67809c75f63098746b282b7cbc45c784ffc74ee` on `master`.
Issue: [#139](https://github.com/edithatogo/rcagent/issues/139).
PR #141 was received at `65ca2ba1411894b071fddd330e475f7fae4534dd`.
Its historical receipts remain intact. Open PRs #289–291 at initial inspection
owned separate cognitive-autopsy work; this lane does not edit those files.

The original specification's owned paths expand for this user-authorised
continuation only to the AcciMap evaluation module, its focused test files and
the existing Mermaid package's AcciMap qualification tests. No shared schema,
D1/D2 implementation, workflow, dependency, lock, allowance or action-management
infrastructure is changed.

## Fit and implementation decisions

Reuse the canonical safety-work record, `accimap-1.0`, existing named profiles,
D1/D2 public replay functions, Track 18 `accimap-beta`, the existing standalone
wrapper, and existing release/package builders. Standard-library dictionaries,
sets, copying and descriptive counts suffice. No new graph framework,
diagramming dependency or investigation engine is justified.

The two current profiles cover the supplied use cases. The original hierarchy
scenario explicitly separates organisation-wide backup policy from local shift
procedure. A custom hierarchy is not added without a concrete reviewed use case.

## Source-linked connector

`connect_admitted_outputs(graph, record, links, *, extraction_case, extraction,
timeline_case, timeline)` accepts one or both complete case/output pairs.

1. Validate the synthetic graph and its exact canonical record.
2. Re-run the established D1/D2 admission and deterministic replay. A supplied
   digest or schema label alone is insufficient.
3. Resolve explicit links with exactly `node_id`, `evidence_id`,
   `output_kind` (`extraction` or `chronology`), `item_id`, and `rationale`.
4. Bind the item to the exact source ID, version, raw UTF-8 digest and byte span.
   Canonical source/evidence fingerprints use the existing canonical JSON-text
   convention. These are different commitments and neither substitutes for
   the other.
5. Require included sources and untransformed verified linked evidence.
   A complete retained view cannot bypass an existing canonical withdrawal,
   redaction or transformation restriction.
6. Return copied graph/record, complete admitted views, exact bindings,
   unmapped node IDs and the linked existing canonical action records.

The result is a retrospective synthetic context view. It is not a D3 recipient
or decision-time packet. Links are caller-declared context, not verified semantic
support. Full D1 uncertainty, D2 event/recording/availability clocks, contradictory
clock assertions and asserted/interval order remain intact. They never create
AcciMap contributory edges. Copying an action does not authorise a transition or
establish effectiveness.

## Track 18 projection and fallback

`render_investigation_mermaid` and the `render-investigation` command produce
the existing external Mermaid type. Generated internal IDs preserve canonical
identities as metadata. Nodes retain statement kinds, source IDs, placement
rationales, factor states, declared review and uncertainty. Edges retain
analyst-declared statuses, support and conflicting evidence. Accessible
description retains record/graph bindings, gaps, recommendations and full linked
canonical action entries.

Unassigned placement cannot be encoded faithfully by Track 18's integer-level
grammar. The producer rejects that projection and explicitly identifies
`render_mermaid` / `render` as the complete native-flowchart alternative.
It does not assign a plausible level or drop a factor.

The producer also rejects incompatible XML/control text, oversized UTF-16
labels/tokens, the existing standalone directive boundary, source bytes beyond
the parser bound and source text beyond Mermaid's standalone default limit.
No field is silently truncated. GitHub Markdown does not natively support
`accimap-beta`; use the registered existing wrapper.

## Facilitation and evaluation

[The scenario pack](../../../evaluation/accimap/workflow-20261220/README.md)
contains four related authored development scenarios in one case family:
conflicting accounts; management versus operations; implemented but ineffective
action; and late/conflicting clocks with missing recipient availability.

`evaluate_analyst_agreement` freezes every submission to the graph/record
binding and requires an explicit expected analyst list. It reports placement
and edge-status denominators, valid/missing/invalid/abstained responses,
comparable pairs, exact agreement and confusion counts. Missing or abstained
responses do not become agreement.

`compare_corrections` reports changed annotation IDs/counts and validity
transitions. Optional time is explicitly caller-declared, not verified.
Annotation differences are not adjudicated corrections or measured facilitator
burden. Participant classes are declarations, not authenticated human identity.
Actual human facilitation, accessibility-user testing and analyst studies remain
separate evaluation work.

## Acceptance and evidence

| Requirement | Evidence required before the corresponding claim |
| --- | --- |
| AM04 original semantics | Existing AcciMap regressions and exact new boundary tests |
| AM04 DOM/layout/accessibility | Actual existing hosted browser suite on the submitted revision; Node DOM checks are narrower |
| AM05 publication | Three-role agent review, exact implementation PR and source identities |
| AM05 integration | Receiving agents' current-head hosted checks and ordinary integration; this lane does not merge |
| AM06 fixed profiles | Authored original-profile use case, exact conversion and parser/DOM evidence |
| AM06 connector/actions | Replay, source/version/span, stale/unknown/restricted input, immutability and action-state regressions |
| AM06 evaluation interface | Complete denominators, nonresponse/abstention, changed items and descriptive output tests |
| AM06 portable preparation | Existing builders and client-conformance evidence with exact scope; no release or actual client execution inferred |

Source checkpoints created during execution outages are recovery records, not
acceptance receipts. Current executed results, prior failed/timing observations,
environment gaps and review dispositions belong in the final verification and
panel records. The original AM04/AM05 historical observations must not be
relabeled as execution at this new head.

## Reproduction and rollback

Use the committed lock and current repository constraints. Rebuild examples with:

```sh
PYTHONPATH=. python evaluation/accimap/workflow-20261220/prepare.py
python -m pytest -q tests/test_accimap.py tests/test_accimap_boundaries.py tests/test_accimap_workflow.py tests/test_accimap_evaluation.py
python -m tools.accimap render-investigation GRAPH --record RECORD
```

The Mermaid tests use the existing package build, strict browser-host check,
Node integration and hosted Playwright harness. Its hosted-only condition stays
in place; do not spoof CI variables to run it elsewhere.

Rollback is a normal revert of this scoped PR. No canonical-record migration or
action-system replacement is required. Existing native-flowchart rendering and
historical evidence remain available.

## Current receipt

[The dated verification and receiving gates](./verification-20261220.md) record
actual source identities, completed checks, retained failures, environment
limitations and the three-role panel. Historical receipts remain unchanged.
