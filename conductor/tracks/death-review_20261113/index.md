# Track 14: Death review and mortality learning

Status: planning and portable guidance delivered; bounded synthetic consumer/guard execution is observed. Combined receiving, broader death-review support, clinical performance and operational deployment remain unqualified.

- [Specification and acceptance criteria](./spec.md)
- [Incremental implementation plan](./plan.md)
- [16 November recommendations and shared implementation order](../frontier-assurance_20261113/recommendations-20261116.md)
- [Metadata](./metadata.json)
- [Evidence ledger](./evidence.jsonl)
- [Scoped planning verification](./planning-evidence.md)
- [Source and authority crosswalk](../../research/death-review/source-map.md)
- [Machine-readable source register](../../research/death-review/sources.json)
- [Workflow and evaluation contract](../../research/death-review/workflow-contract.md)
- [Synthetic acceptance catalogue](../../../tests/fixtures/death-review/acceptance-catalogue.json)
- [Portable death-review guidance](../../../skills/rca-investigation/references/workflows/death-review.md)

This track extends [Track 12 cognitive autopsy](../cognitive-autopsy_20261107/index.md) and depends on the relevant evidence and verification capabilities of Track 13 `frontier-assurance_20261113`. Planning proceeds independently; dependency qualification is required only before a dependent execution or claim.

The source review identified a material NSW transition: CEC says Incident Management **PD2026_036 was published on 9 November 2026**. Older CEC reporting pages still reference PD2020_047. The new policy's complete text was not retrievable in this planning session, so changed requirements and deadlines remain unresolved. The source register preserves that gap instead of treating the old directive as current.

## Potential CTG evidence source — 2 December 2026

The [synthetic CTG adapter](../../../docs/adr/ctg-evidence-adapter.md) is a
Track 12 component with a [separate engineering receipt](../../reconciliation/20261202-ctg-evidence.md).
Its separated scan, waveform, model, contemporaneous-annotation and retrospective
fields may inform future perinatal packet design. No actual death-review packet,
clinical interpretation or operational source admission is qualified here.

## Receiving reconciliation — 13 December 2026

The [integration record](../../reconciliation/20261213-open-pr-integration.md)
and [machine record](../../reconciliation/20261213-open-pr-integration.json)
link PRs #256–259, historical synthetic DR-11 execution and current
evidence-integrity review. The integration PR owns the still-pending combined
hosted checks, final panel disposition, merge and postmerge observations.
Historical source receipts remain intact; NSW/Queensland source applicability,
clinical qualification and operational authority remain unresolved.
