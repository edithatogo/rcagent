# Observation-chart integration and qualification continuation

- Date: 2 December 2026 (Australia/Brisbane).
- Existing PR: [#234](https://github.com/edithatogo/rcagent/pull/234).
- Previously validated source: `988341c5c9e2aa906959cae74a62cc32778b1df5`.
- Current receiving base: `5689d64c5d8db64c7cfdee149b6a7306ced35c2d`.

## Owner decision and scope

After receiving the two integration options, the owner instructed this lane to
proceed with the recommended option: integrate the experimental, synthetic-only
adapter after updated-base checks pass, then continue official-form
qualification. This is explicit authority for the normal protected receiving
merge of PR #234 and bounded follow-up engineering. The earlier draft-only
handoff remains an accurate historical record of the authority then available.

The accepted engineering envelope keeps the adapter optional, the portable
Markdown skill dependency-free, and clinical input/use unqualified. The new
instruction does not supply patient-data authority, form redistribution rights,
clinical deployment approval or acceptance of a new policy revision. Existing
Track 12/13/14 parent acceptance remains open.

## Receiving reconciliation

The prior [Quality run](https://github.com/edithatogo/rcagent/actions/runs/46766865362)
passed all nine jobs at source `988341c5c9e2aa906959cae74a62cc32778b1df5`, tested
through merge `3b1a86e78a88f4d7b2bfb160d062607f421fb9a9` against base
`341b35780e42bfa109346b0164b3c643bc86b42b`. Both Linux interpreters ran 4,479 tests
without skips, including native OCR. Those results remain bound to that merge.

Receiving master subsequently incorporated PRs #235 and #236. The clean local
merge preserves their document/timeline implementation and receipts. The only
file shared by incoming work and this adapter increment is `conductor/index.md`;
its independent entries are both retained. Incoming changes do not alter the
dependency lock, strict validation workflow, repository constraints or adapter
source. The observation implementation and its enforced synthetic-only entry
point are unchanged by this receiving preparation.

The refreshed local run passed repository governance, all strict/static checks
with zero typing diagnostics and the seven regression benchmarks. Full pytest
collected 4,607 cases: 4,543 passed, 52 failed and 12 skipped in 114.50 seconds;
branch-measured coverage was 94.31%. The same socket/process failures remain on
this AF_UNIX-denied host. This local full run is failed evidence, not a hosted
pass. Its retained log SHA-256 is
`f051ea518e5871aea09b5f8aefbcd651c09a33ecb2b446ba7d96c8c7599bcf63`.

Normal checks must run on the refreshed PR head before merge. No branch rule,
typing allowance, coverage floor, test skip or security gate is weakened. The
PR's verification section and retained receiving evidence will record the
actual refreshed source, tested merge, terminal workflows and resulting merge
identity when receiving completes. A planned merge or an earlier successful job is not a completed
receiving event. The optional queued Offline AI workflow remains separately
reported as unexecuted evidence.

## Next bounded qualification work

1. Reverify exact public source identity and reuse conditions for a specific
   official SAGO layout. Record panel geometry, independent date/time fields,
   units and registration anchors before implementing a profile.
2. Use original unbranded fixtures with invented observations for reversible
   development. Do not modify or distribute an official form without established
   rights; public availability alone does not establish those rights.
3. Verify an authoritative Queensland inpatient Q-ADDS master revision. Keep
   the implemented historical SW150 v6 rules pinned while later source content
   is unavailable; do not substitute ambulance, HITH or specialty variants.
4. Measure extraction error and abstention under predeclared transformations.
   Static form recognition, synthetic marks and clinical handwriting have
   different acceptance evidence. Preserve that distinction in receipts.

Normal source verification, registration development, synthetic tests and agent
review continue under the existing instruction. An unavailable source produces
an explicit source gap; it does not create another routine owner-approval gate.
Any newly needed rights, private-data or operational decision remains specific
to that affected scope. Rollback is a normal reviewed revert of the optional
adapter increment, preserving prior evidence and unrelated received work.
