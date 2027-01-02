# Bounded E1 and 1.0 readiness review

## Disposition

The declared source-assessment profile is supported by the inspected code and
retained execution evidence. No material runtime defect was identified within
this review. This disposition covers the bounded application profile and its
diagnostics; it does not establish full NSGC conformance, correct rendering of
every symbol, clinical truth or clinical approval.

**An unconditional 1.0 release-ready decision is not supported by this
snapshot.** Current hosted receiving and publication gates still need final
receipts. The legal/guardian part of PM-C05 remains explicitly unsupported.
Those facts must remain visible in the final requirement and release decision.

The reviewed production input is
`5b1849dd56059c9b2ac2d155174824d413445c43`. The initial documentation/evidence
checkout was `e9ee5bfde21e09071956eda31e94df7838fa2c6b`. A subsequent
documentation and installed-consumer fixture correction at
`625464976f2c40cc0e51f2bc79a1b6b613ec85ca` was inspected separately. It does not
change the reviewed production semantics.

Reviewer: `/root/release_engineering`, a session agent. The reviewer did not
author the clinical rules, normative profile or conformance tests, but did
contribute strict JSDoc typing and corresponding guards to `conformance.mjs` and
`analysis.mjs`. This is therefore bounded agent review with disclosed
implementation overlap, not fully independent implementation authorship,
blinded assessment or human clinical review. No new Node/browser tests were run,
no repository source was edited, and no remote repository action was performed.

## Correct denominators and evidence lineage

| Quantity | Meaning and reviewed evidence |
| --- | --- |
| 12 rules | Application-profile rule identities. Eight cite NSGC resources: three the 2022 revision and five the 2025 correction. Four are project rules: structure, findings, extensions and geometry. |
| 17 tests | Existing implementing-agent TDD test groups, subsequently rerun under the frozen E1 confirmatory protocol. They are included in package totals and are not seventeen additional independent observations. |
| Seven states | `conformant`, `partial`, `unsupported`, `ambiguous`, `inapplicable`, `violation`, `not-assessed`. All are defined and have explicit test assertions in the fixed inventory. |
| 625 tests | Complete later integrated run at production `5b1849d` plus generated-oracle revision `9c212b5`; all passed, including the same seventeen conformance names. |
| 14 mutations | The separate bounded mutation study detected all fourteen selected faults using thirteen unique named tests. It is additional fault-sensitivity evidence with its own denominator. |

The original E1 run used `f8d92e36e86561f60a92813a9a1f56be09c1ee6f`, with
17 passes and no failures/skips/cancellations. Its protocol digest and retained
stdout/stderr match their receipts. The implementation subsequently acquired
strict typing changes; the original source fingerprint must not be relabelled
as the later one. The later 625-test TAP supplies actual execution evidence for
the receiving source. This review verified every conformance test name in both
TAPs and rehashed seven retained E1/integrated/type-gate streams without mismatch.

The original test file, machine profile and normative document were unchanged
between the E1 input and the initially reviewed source. `verification.json`
records their exact hashes and the changed conformance implementation hash.
`rule-case-review.json` supplies a retrospective rule-to-test mapping. It is
labelled as a review product and is not represented as a pre-execution freeze.

The integrated coverage receipt reports 99.82% lines, 97.61% branches and 99.17%
functions against unchanged floors of 90%, 85% and 95%. Local strict
implementation and public-type gates also passed. These are local software
qualification observations, not clinical-performance estimates.

## Requirement recommendations

All local-verification recommendations below remain subject to final receiving
and hosted qualification of the actual release input.

| Requirement | Applicability and recommended status | Evidence boundary |
| --- | --- | --- |
| PM-C01 | Locally verified for the declared twelve-rule application subset. | Exact edition/locator records exist. Eight rules are NSGC-derived; four are project rules. Do not use twelve as a full-NSGC coverage numerator or imply an exhaustive clause denominator. |
| PM-C02 | Locally verified for the bounded source API. | Structural validity is separate from notation conflict. The supplied woman/square conflict is preserved and reported; assigned sex does not infer identity. Condition-specific unknown or absent findings do not establish globally unaffected status. Clinical truth remains unassessed. |
| PM-C03 | Source-semantic checks locally verified; rendered symbol evidence remains separate. | Explicit focus determines the proband premise, consultand is independent, and present/absent/uncertain/unknown/not-recorded observations remain distinct. Carrier/outcome checks do not claim to have inspected drawing geometry. |
| PM-C04 | Locally verified for the exact diagnostic contract. | All seven states are present, each finding carries the required provenance and diagnostic fields, violation takes aggregate precedence, and unresolved results remain counted. Geometry keeps the wider profile partial. |
| PM-C05 | Partial: admitted typed assertions are supported; legal/guardian kinds are intentionally unsupported. | Genetic, adoptive, foster, social and gestational are the actual parentage enum. Gamete contribution and donor information belong to genetic assertions; gestation has its own role. Legal/guardian input is rejected rather than silently aliased. Completing the original broader requirement needs an explicit scope disposition or later schema work. |

The schema's closed parentage enum was inspected directly. The actual legal-kind
rejection is covered by an existing test; guardian exclusion follows from the
same closed enum, and no new guardian test result is claimed. The validator also
rejects a non-genetic carrier paired with genetic parentage in the same scenario
and requires an explicit genetic assertion for a combined genetic/gestational
role. A relationship or display symbol does not supply a genetic edge.

## Standards boundaries and resolved wording

The publisher records confirm the identifiers and editions used for the
[2008 resource](https://onlinelibrary.wiley.com/doi/10.1007/s10897-008-9169-9),
[2022 focused revision](https://onlinelibrary.wiley.com/doi/full/10.1002/jgc4.1621)
and [2025 correction](https://onlinelibrary.wiley.com/doi/10.1002/jgc4.2020).
The reviewed 2022 text supports separating gender and assigned-sex observations
and revising carrier display. The correction supports the bounded gestational,
donor and ectopic-outcome updates. This review read selected textual clauses and
did not independently inspect or redistribute publisher figure plates.

The application expressly deviates from the 2022 alignment assumption for some
children, pregnancies and relatives: it requires supplied observations. Its
extra missingness annotations, foster/social edges, temporal episodes,
alternative hypotheses and mixed/polyzygotic records are identified as project
extensions. Free-text identities outside the bounded mapping stay unassessed.
The terminology dictionary is correctly described as a project vocabulary,
rather than a formal ontology or an imported open-world reasoning system.

A minor wording issue was identified in the original normative table: listing
2008, 2022 and 2025 “in that precedence order” could suggest the wrong priority.
The integrator corrected it at `6254649` to state that 2025 corrections override
applicable 2022 content, while 2008 supplies unchanged conventions. The committed
follow-up document was read and hashed; this finding is closed. The runtime
rule bindings already selected the corrected sources.

## Receiving and publication snapshot

A real hosted failure is retained. Clinical job `164959444084` in run
`53267250418`, source head `6801a37646df01a7be0ed1c3c1bf9652d2d407cc`, passed
625 tests and both type gates, then failed the installed consumer's stale
sixteen-export expectation. The installed package exposed the two new public
APIs. The failure receipt and original artifact digest remain recorded.

Commit `6254649` corrects that fixture to eighteen exact exports and exercises
the conformance and analytical APIs through the installed package. Its local
nine-command verifier passed, including the expected overwrite refusal. This
review read those receipts, checked every exit against its expected value and
independently rehashed the 108,828-byte 0.4.0 tarball as
`b246d68464d5ba1fa63fc604e34f7607f45b7db1451a339a2b729cf3a1314f93`.
Successful hosted requalification is still required; local success does not
erase the failed hosted attempt.

At the integrator-reported publication snapshot, release PR #390 at
`44c653047feb20a715c4746c8e1e6439b82eb84f` still had final required checks queued.
It had not yet been merged or published at that observation. The reviewer made
no fresh remote-status query. `status-snapshot-1.json` preserves the earlier
pending observation; `status-snapshot.json` records the later observed failure
and local repair. Final release/hosted receipts must supersede this snapshot.

## 1.0: internal work and external decisions

| Class | Remaining item |
| --- | --- |
| Internal receiving gate | Complete the required hosted checks after the installed-consumer fixture correction, merge through protections, then bind the passing workflows to the actual receiving commit. Earlier native success is not transferable evidence. |
| Internal distribution gate | Complete the frozen beta release, anonymous post-publication asset verification and installed-consumer verification. A local tarball or rehearsal does not demonstrate public availability. |
| Internal scope/traceability gate | Reconcile the prospective programme statuses with actual receipts, retain PM-C05's unsupported legal scope and the correct 12-rule/8-NSGC/17-test denominators, and record the chosen 1.0 supported/unsupported matrix. |
| Internal reporting gate | Carry author overlap, correlated agent observations, negative experiments and the bounded nature of E1 into the consolidated manuscript and final readiness decision. |
| External upstream decisions | The retained upstream receipt records the two-open-PR capacity limit, needs-human restrictions and a 403 assignment attempt. Maintainer acceptance is independent of standalone distribution. |
| External registry authority | npm namespace/trusted-publisher authority must be verified before registry publication. This review did not establish new authority; it is separate from GitHub release capability. |
| External owner assessment | No owner clinical assessment was reported. Any future Dylan developer/clinical assessment must retain its own scope and cannot be presented as a recruited human cohort or standards-body certification. |

A stable software release can deliberately declare unsupported constructs; it
cannot present those constructs as completed requirements. Once the engineering
gates and scope dispositions are complete, the owner can decide whether the
specified technical 1.0 claim is appropriate. This review neither grants
clinical approval nor requires an unauthorised participant study. Upstream or
journal acceptance must not be substituted for software qualification.

The full source hashes, verified receipt identities, retrospective rule mapping,
primary-source review limits and evolving status snapshot accompany this report.
