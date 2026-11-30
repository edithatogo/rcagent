# Independent acceptance review: diagram semantics and native reuse

For later closure and fresh combined results, see the
[qualification receipt](qualification-results.md). This record preserves the
review state at the exact historical sources identified below.

## Review state and exact sources

This is a bounded source and execution record from the diagram-requirements reviewer. It is not a blanket acceptance of the final combined package, an upstream merge, a protected-branch merge or clinical deployment.

| Component | Exact remote head inspected | Relevant source blobs |
| --- | --- | --- |
| Domain Storytelling PR #220 | `6892d5c85436f2c434c846c068881bdf0c28bea0` | Parser/validator `4ee5d204d575e3bf568e189b3211731f099edb4e`; tests `a6c3974333d99c680f36102d4b365ac297b3fdfb`; renderer `e8a79d5695b4e193496e59cf602e39668671971e` |
| BPMN PR #221 | `5f0d1a4fa71040b2a70481a5daa93b22cbec4c9d` | Adapter/validator `5dd6f6a1022dba23d99b1367499b6833206d693e`; tests `b5d6652b411abd43d60687b58e8e7601bc3daf24` |
| Restored qualification candidate | Base tree `557f38bab869b35d5dd87e8f4e279765b1282bd7` plus the accompanying audit/fixture tree | Candidate commit and final combined hashes must be recorded by its receiving owner after integration. |

The local executor became unavailable during preparation of the review documents. Exact remote source inspection continued through GitHub. The new audit and four native fixtures were restored as Git tree entries; they have not been rerun in the unavailable executor. No successful hosted run or fresh combined acceptance is asserted here.

## Domain Storytelling: corrected findings

The independent review compared the local implementation to [proposal #7942](https://github.com/mermaid-js/mermaid/issues/7942) and the parser/grammar at upstream [PR #7943](https://github.com/mermaid-js/mermaid/pull/7943), pinned to `bsydow/mermaid` commit `9cedf49c0ff9e778bffa3feda326a7b3be688556`.

The following findings are closed by exact-source inspection at PR #220 head `6892d5c85436f2c434c846c068881bdf0c28bea0`:

1. **Actor continuations were linked to the preceding actor instead of the latest work object.** The corrected parser retains `latestWorkObject`. In the proposal's sales/lead/consulting/onboarding chain, both recipient actors now receive a relation from the lead object. Reverse actor continuations also target that work object. A regression checks the actual graph endpoints.
2. **Ambiguous numeric sentence annotations were broadcast to concurrent sentences.** Repeated sequence numbers remain valid, but a numeric annotation that matches several sentences now fails and requires a stable `S_` target. Both exact-ID and unambiguous numeric cases are covered.
3. **An initial actor-to-actor sentence bypassed the required work object.** The initial activity now requires a forward link to a `W_` identifier, with a negative fixture.
4. **Scalar enum fields accepted coercible arrays.** Mode and icon validation now require strings before checking the allowed values; a wrong model kind also fails.

### Remaining Domain Storytelling finding at that exact head

The reverse-continuation rule still accepts a work object as its source:

```text
domainstorytelling-beta
A_A : 1 -- "creates" -> W_A <- "updates" -- W_B
```

The pinned upstream `ReverseActor` grammar requires an `A_` actor. The local loop currently accepts `W_B` and advances `latestWorkObject` to it. The receiving qualification change must require an actor for a reverse continuation and add a negative regression. Until the new source head is inspected and tested, this finding remains open in this receipt.

The root reported 32 passing focused Domain tests for its corrected head. The reviewer inspected the source and test additions remotely after the executor outage; it did not independently rerun that exact remote head. Documented local subset differences, such as built-in icons only and fixed layout, are not treated as full compatibility with the pending upstream implementation.

## BPMN: implementation and correction evidence

The BPMN parser is an MIT-licensed extraction from [upstream PR #8166](https://github.com/mermaid-js/mermaid/pull/8166), pinned to `filipsajdak/mermaid` commit `32b3737dc59262dd166ab258c7dc8a2c28e6df4a`. Original parser/token/type/helper files and their Git blob identities are preserved under `src/bpmn/vendor`; a test recomputes the original Git blob digests. The adapter and SVG layout/routing are independent of Mermaid private renderer modules.

Before the outage, the reviewer executed the strict TypeScript build and **14 BPMN tests, all passing**, after the message-endpoint correction. Those tests exercised:

- Original source identity, declarations, containment, chained arrows, generated IDs and located errors.
- Explicit rejection of unsupported subprocess/call/artifact/association/advanced-event features.
- Participant boundaries, endpoint legality, input bounds, XML-valid text and malformed direct-model fields.
- All supported task/gateway/event symbols and five direction tokens.
- Attached boundary-event geometry, distinct message/sequence symbols, cyclic/parallel layouts and literal markup.
- Actual Mermaid 12.4 parsing and SVG rendering in strict/default and dark configurations, including recovery after a failed parse.
- Connector/caption intersections and message/sequence collinear overlap on the synthetic collaboration example.

An earlier 13-test candidate measured 99.30% line coverage, 90.95% branch coverage and 100% function coverage over the nested BPMN files. That coverage predates the final message-endpoint tests and is not re-labelled as coverage of the exact restored candidate.

A generated synthetic SVG was rasterized with the installed Inkscape executable and visually inspected. This exposed caption crossings and overlapping message/sequence routes; routing was corrected and a new geometry regression passed. This is genuine SVG raster inspection, not browser-layout qualification, and no browser acceptance is claimed from it.

### BPMN message endpoint correction

The independent method reviewer identified invalid message flows originating at a timer start event or targeting an end event. The adapter now enforces the relevant supported-subset rules from [OMG BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/PDF), sections 7.6.2 and 10.5.2–10.5.4:

- Event message endpoints require a message trigger.
- Message throw/end events can send; message start/intermediate-catch/boundary events can receive.
- Intermediate message events accept one message-flow connection in their declared direction.
- General activities and participant pools retain their permitted sending/receiving roles; no unverified task-subtype restriction was added.

The exact remote adapter and test blobs listed above contain these corrections and the forbidden/allowed endpoint regressions. Scalar metadata guards are present before text length/Unicode checks. This closes the identified endpoint defect at source level; fresh exact-head hosted/combined acceptance remains required.

The supported BPMN drawing subset is documented in [bpmn.md](bpmn.md). Unsupported advanced features fail explicitly. This work does not implement BPMN execution, XML interchange or full BPMN conformance.

## Foundation findings reviewed earlier

Two concrete defects in the original foundation commit `c5d84b4` (tree `1b4ab126f0231db572dbdc7e046af23c7af56d48`) were reproduced and reported:

- Retained Mermaid Diagram instances shared a mutable database, so rendering the first instance could render the second model.
- Sandbox rendering searched the outer document rather than Mermaid's iframe SVG.

The root corrected both with per-instance database state and sandbox-aware surface resolution. The reviewer independently ran the four integration tests after correction; retained-instance and sandbox tests passed. This is historical bounded evidence and must not be presented as a fresh check of every later shared-code change.

## Native engine evidence and remaining final gates

The [native reuse audit](native-reuse-audit.md) maps all 28 catalogue leaves and #139. All 17 native source headers passed an actual local Mermaid 12.4 parse without external registrations before the outage. The four restored native fixture files derive from that run and still require current exact-source qualification.

Before claiming the complete combined implementation is accepted, the receiving owner must:

1. Close and recheck the reverse-work-object Domain Storytelling finding.
2. Integrate the remaining SEIPS type and check the final registry, avoiding stale counts from the earlier 11-type intermediate index.
3. Run the final strict build, complete tests and exact-source native/extension browser harness on the restored candidate.
4. Record hosted checks, source/configuration/artifact hashes and any real visual, accessibility or layout failures at that candidate.
5. Preserve the distinction between implemented drawing code and the unclosed clinical/domain integration leaves.

No clinical deployment, upstream acceptance, current hosted-CI success or protected merge is established by this document.
