# Remaining-track plan: documentation review receipt

## Scope and exact inputs

- Date: **20 December 2026 (Australia/Brisbane)**.
- User request: persist the separate Ponytail completion prompts in rcagent.
- Ownership: other agents retain receiving, merging and integration.
- Source base: `d67809c75f63098746b282b7cbc45c784ffc74ee`.
- Initial reviewed source: `8f767ba3fbe82f60cbb29ae55f7e081a2815cb03`.
- Final reviewed source: [`5a9ab829c0113d14d7a35b05ebc4e77692f4f71d`](https://github.com/edithatogo/rcagent/commit/5a9ab829c0113d14d7a35b05ebc4e77692f4f71d).
- Final reviewed source tree: `e89bf483c7ade3098aab14b596801464a429e6f5`.
- This receipt is a documentation-only descendant of that reviewed source.
  It records the reviews; it does not change the four reviewed source files or
  claim that its own recording constitutes another scientific review.

| Reviewed file | Git blob at final reviewed source |
|---|---|
| `conductor/reconciliation/20261220-remaining-track-plan.md` | `f70cf2f1da02544b4718b3f00c9501992661c346` |
| `conductor/index.md` | `d88a33987106e040b93876afde3cfc7069dd3f57` |
| `conductor/roadmap.md` | `c0c2fd9b892f7049e15154adc29ff0d9e3d6571e` |
| `conductor/tracks.md` | `4c7ca87718c528c2c426117a24acce8d1ae2c801` |

The source changes add nine numbered-track prompts and one optional legacy
reconciliation prompt, link them from Conductor navigation and correct the
existing Track 12/14 in-progress display. No runtime, schema, dependency,
model/data payload, workflow or study-authorisation file is changed.

## Root verification

The root used JavaScript checks in `functions.exec` against the proposed text,
the pinned GitHub tree/metadata and published GitHub file readbacks:

| Check | Observed result |
|---|---|
| Track ID / issue / existing metadata state | All 9 agree with pinned source; all are `in_progress` |
| Copyable prompts | 10: one per Track 12–20 plus optional legacy reconciliation |
| Prompt contract incorporation | All 10 explicitly invoke Ponytail full and incorporate the common ownership/resource contract |
| Relative links in the new plan | 26 target checks pass against the pinned tree plus proposed files |
| Anchors in available target text | 10 checks pass |
| Markdown shape | One H1 per reviewed document; 10 balanced text prompt fences |
| Initial publication | All four source files read back byte-for-byte; native commit confirms the exact base and four-file-only diff |
| Correction | Native commit confirms one changed plan line; complete corrected plan readback matches the proposed text |
| Runtime/hosted tests | Not run or claimed by this documentation task |
| Research runs | None executed by this documentation task |

The local executor disconnected during source inspection. The GitHub connector
remained available and was used for publication and verification. This is not a
claim that the required hosted checks passed; receiving agents own those checks
and integration. No runtime tests were added for this documentation-only change.

## Review panel outcome

| Role | Agent | Verdict on final reviewed source | Open findings |
|---|---|---|---|
| Acceptance | `/root/completion_plan_scope_review` | ACCEPT | None |
| Evidence integrity | `/root/completion_plan_evidence_review` | ACCEPT | None |
| Safety/privacy | `/root/completion_plan_safety_review` | PASS | None |

All three reviewers inspected the initial source and verified the exact final
correction. The initial P3 finding and its disposition are retained below.
No disagreement or acceptance-blocking abstention remains.

Reviewer class is **AI agent** for all three roles. The exact serving model
revision was not exposed. Shared model-family limitations and correlated error
remain; these are not independent human reviewers or independent statistical
evidence. Fresh-context review briefs do not remove those limitations.

Results below summarise the reviewers' returned findings and limitations.
The primary review instructions and final-delta instructions are preserved as
issued. This receipt accepts documentation only: no track completion, clinical
qualification, operational approval or historical run attestation is implied.

## Acceptance review

- Agent: `/root/completion_plan_scope_review`.
- Input: `8f767ba3fbe82f60cbb29ae55f7e081a2815cb03`, followed by the exact correction at `5a9ab829c0113d14d7a35b05ebc4e77692f4f71d`.
- Verdict: **ACCEPT**.
- Context: Inherited parent context; also performed the initial read-only scope audit.

**Findings and disposition:** P3 acceptance-P3-01: the initial Track 12 package-map row grouped CAW25 reporting into conditional CAW23–CAW25. Corrected in the final source to distinguish conditional CAW23, optional CAW24 and CAW25 reporting. Native one-file/one-line delta verified; finding closed. No unresolved acceptance findings.

**Evidence inspected:** Read the complete initial plan and all three navigation deltas, then verified the native final commit, parent, tree and one-line correction. Checked governing Conductor records, nine scope mappings and relevant DR, AM, DM, FAW, DE, TC and IR package coverage.

**Abstentions and limitations:** Documentation acceptance only. No runtime tests, browser studies, model experiments, hosted CI, private-data work, writes or publication. Did not independently execute the root's link/count checks. Does not establish track completion, scientific validity, clinical applicability or operational authority.

### Primary instructions

```text
Perform final documentation ACCEPTANCE review now at exact commit 8f767ba3fbe82f60cbb29ae55f7e081a2815cb03 in edithatogo/rcagent, parent d67809c75f63098746b282b7cbc45c784ffc74ee. Read conductor/reconciliation/20261220-remaining-track-plan.md fully and the small index.md/roadmap.md/tracks.md delta. All your scope corrections are incorporated. Use pinned GitHub connector reads, no writes or execution. Check all nine standalone Ponytail assignments plus optional legacy, complete package coverage, no dispatch/false completion, resource/authority constraints and user-reserved integration. Return structured verdict with commit, findings/severity/location, evidence/instructions inspected, abstentions, correlated-agent limits and unavailable exact serving revision. This is docs-only acceptance, not approval of scientific claims, CI or track completion.
```

### Final-source delta instructions

```text
The P3 correction is published at exact source commit 5a9ab829c0113d14d7a35b05ebc4e77692f4f71d, parent8f767ba3fbe82f60cbb29ae55f7e081a2815cb03, tree e89bf483c7ade3098aab14b596801464a429e6f5. Only diff is the Track12 summary-row phrase from 'conditional CAW23–CAW25' to 'conditional CAW23, optional CAW24 and CAW25 reporting'. Verify that one-file/one-line delta via native commit read and provide final docs ACCEPT/REJECT sourcebound verdict, previous finding closed or unresolved. No need to reread unchanged document/governance or expand review.
```

## Evidence integrity review

- Agent: `/root/completion_plan_evidence_review`.
- Input: `8f767ba3fbe82f60cbb29ae55f7e081a2815cb03`, followed by the exact correction at `5a9ab829c0113d14d7a35b05ebc4e77692f4f71d`.
- Verdict: **ACCEPT**.
- Context: Started without inherited parent transcript; received the exact review brief and later the acceptance finding/delta.

**Findings and disposition:** Concurred with acceptance-P3-01 and verified the canonical CAW23–CAW25 definitions and exact final replacement. No unresolved hard-gate or other evidence-integrity findings.

**Evidence inspected:** Read the complete initial plan, four-file native diff, final native commit and full final-plan text comparison. Independently checked nine pinned metadata states and ID/issue mappings, relevant package/receipt boundaries and live PR #289–291 heads during review. Read standing decisions, product guidelines, constraints and relevant workflow sections.

**Abstentions and limitations:** Read-only documentation/source-record review. No tests, studies, model calls, repository mutations, publication or merges. Does not claim the root's structural checks as its own execution or attest to unobserved historical runs. Live PR observations may subsequently change. No scientific qualification or dispatch authority.

### Primary instructions

```text
You are the EVIDENCE-INTEGRITY reviewer for a documentation-only rcagent change. User asked to save previously supplied separate Ponytail completion prompts for all remaining tracks in the repository; other agents own merging/integration. No implementation dispatch, experiments or merging is authorised by this documentation task. Read-only. Repo edithatogo/rcagent exact proposed commit 8f767ba3fbe82f60cbb29ae55f7e081a2815cb03, parent d67809c75f63098746b282b7cbc45c784ffc74ee. Changed: conductor/reconciliation/20261220-remaining-track-plan.md (new), conductor/index.md, conductor/roadmap.md, conductor/tracks.md. Use GitHub connector tools via functions.exec / ALL_TOOLS discovery (mcp__codex_apps__github_fetch_file or fetch); executor unstable so no need for local execution. Read AGENTS.md, standing review decision conductor/decisions/20260830-001-legacy-agent-review.md and the new plan fully. Check exact track IDs/issues and package scopes against pinned source as needed, the nine in_progress metadata states and Track12/14 marker fixes, source/PR snapshot boundaries, absence of false qualified/completed claims, separation of admitted vs candidate data/models and actual vs synthetic/agent evidence, preservation of frozen/consumed experiments and attempts. Proposed plan includes9separate scopes12–20 plus optional historical reconciliation, sourcebase pinned, existing PR289–291 heads, 2implementationlanes and no mergers. Root structural checks:26relative links/10anchors,10fenced prompts,9mapping checks; do not treat root checks as your own execution. Return a concise structured review verdict, exact inspected commit/files/evidence, all findings with severity/location, disagreement/abstentions/limitations and whether hard findings block docs acceptance. Disclose exact serving model revision if actually exposed; otherwise unavailable. You must not write files, publish, run studies, contact people or change repo state. This panel is documentation review, not independent human review or scientific qualification.
```

### Final-source delta instructions

```text
Correction now published: final source 5a9ab829c0113d14d7a35b05ebc4e77692f4f71d, parent8f767ba3fbe82f60cbb29ae55f7e081a2815cb03, tree e89bf483c7ade3098aab14b596801464a429e6f5. Single-line Track12 summary fix to 'conditional CAW23, optional CAW24 and CAW25 reporting'. Please verify bounded one-line native delta and finish your structured verdict against this exact source. No need to expand into further study/experiment audits; this is docs only, all unchanged evidence from initial read applies.
```

## Safety/privacy review

- Agent: `/root/completion_plan_safety_review`.
- Input: `8f767ba3fbe82f60cbb29ae55f7e081a2815cb03`, followed by the exact correction at `5a9ab829c0113d14d7a35b05ebc4e77692f4f71d`.
- Verdict: **PASS**.
- Context: Started without inherited parent transcript; received the exact review brief and later the acceptance finding/delta.

**Findings and disposition:** No blocking or other safety/privacy finding requiring correction. Verified acceptance-P3-01's correction without weakening any boundary. No confidential case material, credentials or private clinical instrument content observed in the changed text.

**Evidence inspected:** Read the complete plan and all ten prompt blocks, navigation/status text and native comparisons. Verified the one-line final delta and full plan text. Inspected AGENTS, product guidelines, standing/prospective decisions, relevant workflow/constraints and canonical death-review, HEAPS and frontier observation/authority gates.

**Abstentions and limitations:** Document inspection, not an automated secrets scan or actual isolation test. No abstention from documentation acceptance; does not attest to historical runs, current live PR authorisation state, data admissibility, policy applicability, human observations, hosted validation or operational safety. No writes, dispatch, implementation, experiments or external communication.

### Primary instructions

```text
Act as SAFETY/PRIVACY reviewer of docs-only rcagent prompt/plan update. User requested repository persistence of separate Ponytail completion prompts for remaining tracks; has explicitly left merging/integration to other agents. Scope is read-only review, no track implementation, experiments, dispatch, messages to people, writes or repository mutations. Repo edithatogo/rcagent proposed commit8f767ba3fbe82f60cbb29ae55f7e081a2815cb03, parentd67809c75f63098746b282b7cbc45c784ffc74ee. Newfile conductor/reconciliation/20261220-remaining-track-plan.md; modified conductor/index.md,conductor/roadmap.md,conductor/tracks.md. Read pinned files through GitHub connector via functions.exec and ALL_TOOLS discovery; executor unstable. Read AGENTS.md,product-guidelines and standing review decision20260830-001. Review complete plan for permission/ownership/resource leakage: at most2independent implementation lanes, existing integrator unchanged; no new spend/credentials/paidrunners/private clinical data on public infrastructure; named Mammoth/Elephant/Nemotron free-public-only/no localfallback; PR289 frozen28slotCPUstudy preserved,no rearm/reprepare/rerun; candidate datasets require exact provenance/access/licence; authority/clinical/human observations retained for deathreview DR21–23,HEAPS,FAW19/22 and facilitation. Check all10copyablepromptblocks incorporate commoncontract and cannot imply dispatch/merging/archival/release. Verify no confidential content or unjustified independent/clinical qualification claims. Return structured exact-source verdict with inspected evidence, instructions, findings(severity/location), any disagreement/abstention/limitations, serving model revision unavailable unless exposed, and whether hard findings block documentation acceptance. This is agent document review, not human/clinical/operational validation.
```

### Final-source delta instructions

```text
Correction now published: final source5a9ab829c0113d14d7a35b05ebc4e77692f4f71d, parent8f767ba3fbe82f60cbb29ae55f7e081a2815cb03, treee89bf483c7ade3098aab14b596801464a429e6f5. Only Track12 summary phrase changed to 'conditional CAW23, optional CAW24 and CAW25 reporting'. Please verify this bounded native delta, then finish exact-source structured verdict without further audit expansion. Unchanged governance/docs from initial read still apply.
```

## Handoff and rollback

The implementation plan is ready for the existing receiving lane to assess
through the normal protected PR process. This task does not merge, dispatch
workers, close/archive tracks, execute studies or change receiving authority.
Reverting the documentation commits removes this plan/navigation update without
altering runtime behaviour or frozen research evidence.
