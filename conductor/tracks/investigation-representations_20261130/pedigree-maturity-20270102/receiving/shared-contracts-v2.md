# CM01 shared-contract decision, revision 2

**D selects the design implemented in incoming PR #397 for the next 0.4 candidate, subject to receiving gates.** The current D branch still contains A's 18-export runtime. This decision and its imported receipts do not merge the 32-export candidate or declare full scientific acceptance.

The initial [revision-1 proposal](shared-contracts-v1.md) kept A's new conformance API and proposed 11 additions. PR #397 supplies a qualified alternative: retain the two analytical contracts as separate APIs, select B's 14-rule source-assertion contract, and expose 32 root symbols. Its 102 tracked package files match the stated qualified source `c1293567f892f92efb4ebe8780d09771c0a41a7f` at observed transport head `da2760e8381bcb409c442703941c242c178e1768`.

| Boundary | Revision-2 decision |
| --- | --- |
| Canonical schema | Keep 0.3.0 and existing legacy-version boundaries; no source migration |
| Conformance | Select `nsgc-2025corr-source-assertions`, integer revision 1, for the unreleased 0.4 candidate; 14 rules are a bounded source inventory |
| Prior A conformance | Preserve its 12-rule map, profile names and original reports as historical evidence; do not alias them to B's different report or silently claim backward compatibility |
| Admission | Use export admission for reports disclosing source values; invalid canonical input and denied admission throw; a requested unimplemented profile returns unsupported |
| Analysis | Keep `projectPedigreeAnalysis` / `autosomal-dag-v1` and distinct `projectPedigreeForKinship2` / `explicit-diploid-autosomal-v1`; missing-parent and founder assumptions remain explicit |
| Interchange | Preserve legacy format selectors and add explicit profile selectors plus separately named functions; retain loss ledgers and canonical sidecars |
| Public inventory | A has 18; incoming candidate has 32 with 14 additions. The initial 29-symbol proposal was never a qualified inventory |
| Historical beta | The qualified 0.3.2 artifact is unaffected; this is a deliberate change to an unreleased candidate API |

The incoming normative profile documents the changed report shape, admission operation, unsupported-profile behavior and version boundary. That explicit transition is preferable to treating A and B's different meanings as aliases. The source map still needs exact stable locator reconciliation before full E1 acceptance; no 12-plus-14 independent requirement count is made.

The candidate receipts close the three independently reproduced implementation findings: unresolved consanguinity, contradictory MZ founder assumptions, and duplicate import admission before final transformation. Current-source qualification reports 664 passing tests, strict public/implementation types, nine installed-package outcomes and the unchanged seven-family/221-cell E4 replay. D independently checked the source and retained artifacts; it did not rerun the R producer.

Receiving remains blocked at the inspected head: all 153 C preparation files are missing from its tree, D's current manuscript amendments must survive reconciliation, and hosted/native plus broader study gates remain open. [D's audit](incoming-pr397-audit.json) and [PR finding](https://github.com/edithatogo/rcagent/pull/397#issuecomment-8303623906) preserve the observed failure. Do not apply the old B handoff patch or overwrite either evidence branch.
