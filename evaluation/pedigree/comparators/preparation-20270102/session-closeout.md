# CM01 lane C session closeout

Date: 2 January 2027, Australia/Brisbane. Live-state observation:
2027-01-02 08:43:08 UTC (18:43 AEST).

**Lane C's preparation and evidence reconciliation are delivered in
[PR #392](https://github.com/edithatogo/rcagent/pull/392). This session closes after
publishing this record. Expanded E3 execution and full CM01.12 acceptance remain open.**

The [complete handoff](CM01-C-handoff-report.md) contains source/licence pins,
corpus accounting, actual bounded E3/E5 results, failed attempts, review repairs
and interpretation limits. The [machine-readable closeout](session-closeout.json)
records receiving owners and gates. This append preserves the original 92-file
freeze and all earlier observations.

## Exact delivered identities

| Delivery | Local commit | Published equivalent | Complete tree |
| --- | --- | --- | --- |
| Source/corpus/design | `5a6acda428b28d53a6740da8b628a7ed99ae6ee8` | `e5e68119ca9d0dd27673e224a42f93b6c6b581eb` | `bb2c48576b3a1d9e5369da9b454e87a9ac8a00b2` |
| Reviewed repair | `65bc780fa0016a7cf5bef051bcb08a142246f64e` | `21824dfdd1bb9815689e4517f18575cf41af7a06` | `3c8a3bd543e1df39af87d55573aa9467978e538b` |
| Evidence handoff | `8907254b836c0dff260d6c558368f4985e4d0c82` | `aac0f644146f1fe967f48d50330daf30c8dff87b` | `ec7b9cc94b05cfbf0969e0a065e21eb71c6c891c` |

All three complete local/published trees were verified equal. This closeout
extends the last pair; its publication identity is recorded on PR #392 to avoid
a self-referential commit hash.

## Reconciled repository state

Live `master` is `4b12b0b4db4240ddc09e11f78b5c1053dd6b24a3`, advanced from
programme commit `5f4bc0cffb901cb0b666224dc27ca46ec7719128` by PR #390's release
automation. Its changed paths do not overlap this closeout. This branch remains
based on the programme commit and is extended without rebasing or overwriting
the newer release work.

At the observation, PR #388 is open/unmerged at
`2cb726ef8a58882d651c032b64a408ca42aab49c`; PR #391 is open/unmerged at
`0222376fac1cb635f79a106e873492996002213a`; PR #392 is open/unmerged at
`aac0f644146f1fe967f48d50330daf30c8dff87b`. The live API reports all three as
non-draft; this is not acceptance. D remains sole receiving integrator.

At #392's pre-closeout head, Dependency Review, Quality, Mermaid diagram
extensions, Privacy and secrets, and OpenGrep SAST pilot are queued. Two unrelated
cognitive-autopsy workflows are skipped. Exact run IDs are in the JSON record.
No hosted success is claimed; these observations do not apply to a later head.

## Results carried forward

Preparation passed ten tests, including 2,080 graph-pair comparisons against an
exhaustive oracle. The retained 54 synthetic inputs yield 55 family-ID instances
in 24 topology groups, with one malformed negative. Six original candidates
passed 423 whole-topology comparisons; **zero holdouts are admitted**. The frozen
plan has 30 common-task slots/90 attempts and 52 capabilities across five tools
(260 cells), all new outcomes `not_run`.

Actual earlier E3 contains 12 cases/36 tool slots/108 primary attempts:
rcagent and pypedigree each pass 12 cases under the retained narrow endpoints;
ped_draw passes eight, fails three and has one execution-error case. The
pypedigree scorer repair and all three 30-second ped_draw timeouts remain.
Later rcagent-only applicability passes 12 cases/36 attempts on the consumed
corpus. These observations do not establish a uniform rendered-edge comparison.

Actual later E5 contains eight authored families and 26 distinct questions:
three fresh sessions of one reported model family produce 78/78 correct
closed-choice exposures and 0/51 critical misreads, with no abstentions, missing
or invalid responses or retries. The source and freeze identities, independent
hash audit, instrument ceiling, image-attestation limits and unresolved
adjudicator identity remain explicit in the handoff. These repeated exposures
do not establish population accuracy, equivalence or full CM01.12 acceptance.

C ran no comparator, model reader or scorer. This closeout adds no experiment.

## Remaining gates transferred to D

| Gate | Receiving owner | Required disposition |
| --- | --- | --- |
| C-G1 | D | Allocate a released implementation slot; receive exact CM01.9/10 evidence; freeze the authoritative CM01.8 contract. |
| C-G2 | D and corpus owners | Reconcile consumed/generator/template lineages across E3, E5 and CM01.9 before held-out admission. |
| C-G3 | Reserved-slot assignee | Freeze executable case/profile/runtime/oracle bindings and execute the expanded priority-comparator E3 study. |
| C-G4 | D and E5 evidence owner | Resolve distinct adjudicator identity and PM-R01/02 roles; retain tool-trace and blinding-verification limitations. |
| C-G5 | D | Receive source-bound E1–E5 receipts, qualify the combined head and complete one manuscript and supplement. |

The [slot request](https://github.com/edithatogo/rcagent/pull/386#issuecomment-8301883618)
has not been allocated to C in the inspected coordination record. The
[concrete delivery](https://github.com/edithatogo/rcagent/pull/386#issuecomment-8302602587)
already identifies the receiving evidence. Closing this session does not close
these programme gates.

The [failure account](verification/session-failures.json), original red logs,
upstream empty-field bytes, strict-check collection timeouts and packaging
repair evidence remain. E5's missing original raster stderr and unavailable
independent image-tool traces are not reconstructed. C's coordinator's
post-primary unblinded exposure remains disclosed.

Synthetic data only; no recruited humans, new ethics application or paid
provider. One eventual publication covers E1–E5. Protected merge, package
release, manuscript submission and clinical deployment remain separate states.

The first closeout write failed because the workspace had no available disk
space. Removing only 121 generated bytecode files from this session's own
preparation environment recovered space; the failed write and recovery are
recorded in the JSON closeout. Repository evidence and other workspaces were preserved.
