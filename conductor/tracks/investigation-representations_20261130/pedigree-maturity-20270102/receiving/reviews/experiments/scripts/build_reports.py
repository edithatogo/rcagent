"""Assemble sidecar reports from completed bounded verification receipts."""
import json
from pathlib import Path
import shlex
from audit_support import OUT, P, E, F, CBASE, PINS, ROOTS, digest, now


def load(name):
    return json.loads((OUT / 'new-verification' / name).read_text())


def write(name, value):
    p = OUT / name
    p.write_text(value if isinstance(value, str) else json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    return p


h = load('hash-summary.json')
r = load('retained-recount.json')
e5 = load('e5-parity.json')
d = load('current-manuscript-review.json')
ledger = [json.loads(line) for line in (OUT / 'new-verification/commands.jsonl').read_text().splitlines()]
assert h['passed'] == h['checks'] == 3490 and h['failed'] == h['unresolved'] == 0
assert r['validation']['failed'] == 0 and e5['validation']['failed'] == 0
assert d['hashed_claim_artifacts_failed'] == 0 and d['preserved_research_manifest']['failed'] == 0

failure_explanations = {
    'R008-retained-recount': 'Two row-order comparisons failed in the first audit: authored E4-03/E4-05 order was incorrectly imposed on projected R inputs. Original failed result and script are preserved. R017 uses the exact hash-bound projected corpus, verifies its row content/oracles against the authored corpus and passes all 560 checks.',
    'R009-inspect-order-and-e5': 'Inspection helper stopped with ValueError for an absent comment delimiter. No source execution occurred; corrected read in R010/R011.',
    'R013-corrected-retained-recount': 'Audit helper assumed every projection check contained expected; three explicit-rejection checks use a different shape. Corrected only the audit script; failed stderr and script preserved.',
    'R015-retained-recount-final': 'Audit helper assumed unsupported E4-06 had numerical oracle arrays. Its deliberate unsupported record has none. Corrected only the audit script; final successful recount is R017.',
    'R021-claim-map-and-policy-locations': 'Lookup guessed a repository-root manuscript directory. rg returned 2 for that missing directory and Python raised FileNotFoundError. Actual manuscript is below the programme directory; read successfully at R022.',
    'R030-current-manuscript-binding-review': 'Audit helper did not yet recognise D CSV artifact_path/artifact_bytes/artifact_sha256 column names. Original script/raw outputs preserved. Explicit schema mapping in R032 passes all rows.',
    'R034-final-source-and-log-validation': 'Closing validation detected a concurrent D manuscript edit (other four reviewed files and pinned R/M/C sources unchanged; all raw-log hashes passed). First review and failed closing receipt preserved. R035/R036 inspected and accepted the bounded document delta by a new hash; this was not a producer or integrity failure.',
}
failures = [{**x, 'interpretation': failure_explanations.get(x['label'], 'See retained raw stderr/stdout.')} for x in ledger if x['exit_code']]
open_gates = [
    {'id': 'E5-IDENTITY', 'finding': 'Distinct adjudicator session/model identity is not established.', 'evidence': F + '/adjudication.json', 'disposition': 'Retain explicit limitation. A later review cannot retrospectively identify the original adjudicator.'},
    {'id': 'E5-SCORING-ROLES', 'finding': 'Three frozen reader responses plus one deterministic scorer do not themselves establish the programme three-blinded-scoring-submission / separate-adjudicator contract.', 'evidence': P + '/requirements.json', 'disposition': 'PM-R02 and full CM01.12 acceptance remain open for D.'},
    {'id': 'E5-ADMISSION', 'finding': 'Admission does not bind accepted CM01.9/10 dependencies or C execution-slot allocation.', 'evidence': F + '/original/admission.json', 'disposition': 'Report the observed stored-response scores without claiming full admission acceptance.'},
    {'id': 'E5-LINEAGE', 'finding': 'Full cross-corpus/generator template separation is not established. This is missing exclusion evidence, not a demonstrated duplicate.', 'evidence': CBASE + '/late-e5-reconciliation/reconciliation.json', 'disposition': 'Keep held-out status qualified.'},
    {'id': 'E5-MODALITY', 'finding': 'Sixteen image-case attestations are retained; independent raw image-tool trace and complete blinding adherence are unavailable.', 'evidence': F + '/adjudication.json', 'disposition': 'Scores remain conditional on recorded actuallyViewed declarations.'},
    {'id': 'C-EXPANDED', 'finding': 'Thirty expanded slots / ninety attempts / 260 capability cells are prospective; zero admitted holdouts; no new expanded comparison executed.', 'evidence': CBASE + '/comparison-design-v1.json', 'disposition': 'Do not pool with original E3 or count preparation as completed results.'},
]

claim_notes = {
    'C01': ('binding_only', 'Historical receipt bytes verified; no historical qualification rerun.'),
    'C02': ('retained_TAP_recount', '17/17 retained TAP tests. Direct E1 result is at f8d92e36e86561f60a92813a9a1f56be09c1ee6f; do not relabel this individual receipt as a fresh 5b1849d run. Integrated E2 is separate evidence.'),
    'C03': ('retained_TAP_recount', '625/625 retained tests at the stated production/oracle execution. No suite rerun. Fresh 631-test receiving report is a separate user-reported result.'),
    'C04': ('retained_mutation_record_recount', '14 selected kills and passing baselines; 13 unique named tests. No mutations run here.'),
    'C05': ('bounded_recount_supported', '12 case templates, 13 family-ID instances, 36 slots: 32 pass, 3 fail, 1 execution error. Parsed/graphical endpoints are asymmetric. Corrected pypedigree alias scoring and original negatives retained.'),
    'C06': ('bounded_recount_supported', '12 rcagent slots and 36 completed attempts; only rcagent was rerun on the consumed corpus. No new independent comparator cohort.'),
    'C07': ('saved_output_recomputation_supported', '86 recorded projection/identity predicates reconcile. The 30-check PM-A03 object is duplicated as a separate identity file and counted once. Stored R matrices reproduce 48/48 checks in five cases; E4-06 remains unsupported. B route is separate.'),
    'C08': ('manifest_integrity_only', 'Scalability receipt/archive hashes verified. No scalability producer or independent full endpoint recount in this audit.'),
    'C09': ('stored_response_full_JSON_parity_supported_with_open_acceptance', '78/78 correct, 0/51 critical, 26/26 per condition, 24/24 ceiling family-condition cells; 170 checks pass. Full stable JSON equals the primary. Distinct adjudicator, scoring-role mapping, admission and lineage remain open.'),
    'C10': ('artifact_binding_only', 'Bundle bytes are hash-bound. This audit did not fetch its refs, restore a checkout, or re-run git bundle verify.'),
    'C11': ('artifact_binding_only', 'Historical hosted-failure receipt hash verified; no hosted run or current remote status claim here.'),
    'C12': ('artifact_binding_only', 'Installed-consumer repair evidence hashes verified; no installed-consumer run here.'),
    'C13': ('manifest_integrity_only', '221 evidence-integration artifact entries verified. No API experiments repeated; integrity is not scientific acceptance.'),
    'C14': ('artifact_binding_only', 'Registry bytes verified; literature completeness, current external rules and dataset admission not re-audited.'),
    'C15': ('artifact_binding_only_outside_E3_E5_focus', 'Copied B final report is size/hash-bound. B 221-cell / 7-family / 1189-transmission results were not recomputed by this reviewer and remain separate.'),
    'C16': ('preparation_supported_binding_incomplete', 'C handoff agrees with the observed preparation limits. Current map supplies only repositoryEvidencePath and an empty artifacts array; exact proposed hash binding is supplied separately.'),
}
claims = []
for claim in d['current_claim_map']['claims']:
    status, note = claim_notes[claim['id']]
    claims.append({'claim_id': claim['id'], 'title': claim['title'], 'reported_result': claim['result'],
                   'declared_input_revision': claim['inputRevision'], 'audit_status': status, 'finding': note,
                   'evidence': [{'repository_relative_path': str(Path(P) / a['path']), 'bytes': a['bytes'], 'sha256': a['sha256']} for a in claim['artifacts']],
                   'path_only_evidence': claim.get('repositoryEvidencePath')})

compact_e3 = {k:v for k,v in r['E3'].items() if k not in ['negative_cases', 'implementation_hash_bindings']}
compact_e4 = {k:v for k,v in r['E4'].items() if k not in ['matrix_rechecks', 'matrix_sources', 'historical_projection_versions']}
audit = {
    'schema_version': 1, 'created_at_utc': now(), 'record_type': 'bounded_read_only_receipt_and_manuscript_review',
    'status': 'bounded_verification_complete_with_documented_programme_and_claim_binding_gaps',
    'programme_completion_asserted': False, 'scientific_or_clinical_acceptance_asserted': False,
    'authorised_output_root': str(OUT),
    'scope': 'Existing synthetic E1-E5 records, hashes, archived output recount, one unchanged deterministic E5 scorer replay, and D current manuscript E3/E4/E5 review. No production writes or new producer experiments.',
    'source_pins': {k:{'root':str(ROOTS[k]), 'revision':PINS[k], **h['snapshots_after'][k]} for k in PINS},
    'D_current_review': {'root': d['root'], 'HEAD': d['HEAD'], 'documents': d['documents'],
                         'reviewed_working_tree_amendments': d['reviewed_documents_are_working_tree_amendments'],
                         'review_finding': d['review_finding'], 'review_updates': d.get('review_updates', []),
                         'binding_receipt': 'new-verification/current-manuscript-review.json'},
    'integrity': h,
    'retained_record_recount': {'validation': r['validation'], 'E1_E2': r['E1_E2'], 'E3': compact_e3, 'E4': compact_e4,
                               'detailed_receipt': 'new-verification/retained-recount.json'},
    'E5_score_replay': {k:e5[k] for k in ['validation','analysis_original_sha256','analysis_replayed_sha256','byte_identical_analysis','stable_JSON_equal','stable_JSON_canonical_sha256','analysis_differences','counts','modality_summaries']},
    'E5_identity_and_limits': e5['identity_and_inference_limits'],
    'current_claim_map_integrity': {'claims':d['current_claim_count'], 'hashed_artifacts':d['hashed_claim_artifacts'],
                                  'passed':d['hashed_claim_artifacts_passed'], 'failed':d['hashed_claim_artifacts_failed'],
                                  'format_checks':d['format_checks'], 'path_only_claims':d['path_only_claims']},
    'preserved_D_research_manifest': {k:v for k,v in d['preserved_research_manifest'].items() if k != 'checks'},
    'claims': claims, 'open_acceptance_gates': open_gates,
    'new_producer_runs': {'readers':0, 'models':0, 'comparators':0, 'R_or_kinship2':0, 'Node_tests':0, 'mutations':0},
    'existing_deterministic_E5_scorer_runs_in_new_audit': 1,
    'prior_report': {'markdown':'prior/prior-report.md','json':'prior/prior-audit.json','raw_prior_logs_recovered':False,'reconstructed_from_conversation':True},
    'new_execution_receipts': {'ledger':'new-verification/commands.jsonl','raw_log_directory':'logs/','failed_commands':failures},
    'not_performed': ['Derived E5 figure/output regeneration (13 output hashes checked)', 'Expanded comparator/reader cohort',
                      'Reproduction of B numerical route', 'Current 631-test receiving suite or type checks',
                      'Complete new E3 semantic/geometry scorer replay', 'Current GitHub PR/CI/release refresh',
                      'Programme or clinical acceptance'],
    'latest_user_reported_receiving_result': {'A_revision':'7495672192d0c0c5fea158e988b7a18858b330bf', 'Node_tests':631,
                                            'additional_release_tests':6, 'coverage_percent':[99.82,97.61,99.17],
                                            'public_and_production_types':'reported_passed_by_D', 'independently_reexecuted_here':False},
    'remote_publication_basis': d['remote_publication_basis'],
}
write('audit.json', audit)
write('c16-proposed-binding.json', {'claim_id':'C16', 'inputRevision':'638fa439b3e2af54dd68bda87558e9ecea2af436',
                                  'artifacts':[{'path':d['path_only_claims'][0]['proposed_programme_relative_artifact_path'],
                                                'bytes':d['path_only_claims'][0]['bytes'], 'sha256':d['path_only_claims'][0]['sha256']}],
                                  'verification':d['path_only_claims'][0],
                                  'application_status':'Proposal only. D owns any amendment to shared manuscript files.'})

write('claims.md', f'''# Bounded E1–E5 receipt audit and claim table

**Decision:** The retained E3/E4/E5 counts are reproducible within this audit's scope. D's reviewed amendment preserves the important negative results, source distinctions and unresolved acceptance gates. **This is not completion or scientific/clinical acceptance of E1–E5.** The current C16 claim still needs a hash/size binding; a concrete entry is supplied in `c16-proposed-binding.json`.

All programme-relative paths below are relative to the exact repository directory:

`{P}/`

Pinned sources: research `{PINS['R']}`; consolidated manuscript `{PINS['M']}`; C `{PINS['C']}`. D's preserved receiving commit is `{d['HEAD']}`. The amended manuscript files were reviewed as working-tree bytes, identified in `manuscript-review.md`, not misidentified as the original documents at that commit.

## Exact observations and claim boundaries

| Claim / object | Positive and negative observations | Exact programme-relative evidence paths | Boundary |
| --- | --- | --- | --- |
| C02 / retained E1 | 17 tests, 17 pass, 0 fail/skip/cancel/todo | `receiving-evidence/standards-evidence/e1-result.json`; `receiving-evidence/standards-evidence/e1.stdout.tap` | Direct receipt source `f8d92e36e86561f60a92813a9a1f56be09c1ee6f`; no new E1 execution |
| C03–C04 / retained E2 | 625/625 TAP; 102 named groups; 14/14 selected kills and passing baselines; 13 unique mutation test names | `experiments/e2/RESULTS.json`; `experiments/e2/mutation/attempt-1/summary.json` | Finite selected faults; current 631 receiving tests are separate and were not rerun here |
| C05 / original E3 | 12 case templates, 13 family-ID instances, 5–13 people; 36 slots: **32 pass, 3 fail, 1 execution error**; 108 attempts: **105 completed, 3 execution errors/timeouts** | `experiments/evidence/e3-composite-receipt.json`; `experiments/evidence/e3-case-table.csv`; `experiments/evidence/e3-v1c-raw.zip`; `experiments/evidence/e3-v1d-raw.zip` | Original plugin commit `420e989666e28370d2a694aef4072bb82345a821`; nonuniform graphical endpoints |
| C06 / integrated E3 | rcagent only: **12/12 passing slots, 36/36 completed attempts** | `experiments/evidence/integrated-applicability-v1.json`; `experiments/evidence/integrated-e3-case-table-v1.csv`; `experiments/evidence/integrated-applicability-v1-raw.zip` | Source `5b1849dd56059c9b2ac2d155174824d413445c43`; same consumed corpus; no comparator rerun/new cohort |
| C07 / integrated E4 | **86/86** recorded projection/identity checks = 54 + 2 + 30; **48/48** stored-matrix checks = 19 phi + 14 inbreeding + 15 structural; **5 supported cases, 1 unsupported** | `experiments/evidence/integrated-e4-v1/projection-receipt.json`; `numerical-receipt.json` and `genomics-identity-receipt.json` in that same directory; raw archive above | PM-A03's separate 30-check file duplicates the embedded object; count once. No R/kinship2 rerun. B's 221 cells are separate |
| C09 / E5 | **78/78 correct; 0 incorrect/abstained/missing/invalid/unsupported-image classifications; 0/51 critical misreads; 26/26 per condition; 24/24 ceiling family-condition cells** | `experiments/evidence/e5-reading-v2/primary/analysis.json`; `original/R01.json`, `original/R02.json`, `original/R03.json`, `adjudication.json` under `experiments/evidence/e5-reading-v2/` | Eight authored families, 26 unique questions, 17 critical questions, three correlated same-model-family agents; no clinical or population inference |
| C16 / expanded C | **0 admitted holdouts; 0 new expanded executed slots**; 30 slots / 90 attempts / 260 capability cells planned | Repository-relative `{CBASE}/CM01-C-handoff-report.md`; `{CBASE}/comparison-design-v1.json` | Preparation is distinct from original E3; no pooling |

### E3 negative cases, not hidden by totals

| Tool / case | Outcome | Retained observation |
| --- | --- | --- |
| ped_draw E3-07 | Failed | Three children and their displayed genetic links missing with one represented parent |
| ped_draw E3-09 | Failed | Three displayed parent links changed; common parsed-semantics and glyph checks passed, tool-specific rendered-edge check failed |
| ped_draw E3-10 | Execution error | First-cousin case exceeded the 30-second ceiling on all three attempts |
| ped_draw E3-12 | Failed | Six hyphenated identifiers altered |
| pypedigree original E3-07 / E3-09 | Scoring failure | Layout aliases were counted as new source people; original 10/12 result retained, corrected scorer yields 12/12 |
| Interrupted E3-v1b | Incomplete | 17 completed passing slots; host exit 120, exact interruption cause unestablished; not pooled into 36-slot primary result |

rcagent and pypedigree each pass 6/6 common and 6/6 boundary cases. ped_draw passes 6/6 common and 2/6 boundary cases. This audit compares recorded predicates/raw receipts/CSV and one saved SVG viewBox per completed slot; it does not rerender or independently rederive every semantic/geometric endpoint.

## Verification performed

- **3,490/3,490** enumerated hash/size comparisons; zero failures or unresolved bindings; **934 unique pinned file/revision identities**. Repeated references are counted as checks, not independent artifacts or experimental observations.
- **Nine ZIPs / 2,326 members**: all names and contents agree with the corresponding manifests; no missing, extra or duplicate members. Archives were read in memory.
- **560/560** retained-record checks, including E3 receipt/CSV parity and recomputation of the 48 numerical predicates from archived R matrices.
- **170/170** E5 parity/recount checks. All stable primary JSON, all 78 question records and exact stdout match. The new analysis differs only in `/analysedAt` and `/submissionFreezeSha256`; the new freeze differs only in time and three local input paths. The replay is not byte-identical primary JSON and creates no reader observation.
- Original M map: **38** hash-bound artifacts across **14** claims. Current D map: **39/39** hash-bound artifacts across **16** claims; JSON/CSV/Markdown agree. C16 is an additional path-only entry, outside those 39.
- All **100/100** research-manifest files match the exact objects in D commit `{d['HEAD']}`. `remote-evidence.md` gives fixed-commit receiving pointers; publication is reported by D, while object equality was verified locally.

## Unresolved roles, admission and inference

The later E5 adjudication record has no distinct adjudicator session/model identity. The named `standards_interop` unblinded peer review is separate evidence; it does not identify that agent as the adjudicator. Three reader responses and one deterministic scorer do not establish the separate blinded-scoring/adjudication requirement. Admission lacks accepted CM01.9/10 and C slot bindings. Full cross-corpus/generator exclusion remains unestablished, not disproven by a detected duplicate. Sixteen image-case declarations remain attestations; independent raw image-tool traces and complete isolation/adherence evidence are unavailable. Backend revision/sampling details are unknown and all confidence values are null.

The expanded C corpus, dependencies, shared-host timings, asymmetric E3 endpoints, E4 assumptions and correlated ceiling E5 exposures therefore remain explicit limitations. No human usability, clinical accuracy, standards certification, equivalence, superiority, release or complete programme acceptance is inferred.

## Failure retention and separation from the prior report

All new executed verification commands and their exit codes are in `new-verification/commands.jsonl`; raw stdin/stdout/stderr are in `logs/` as gzip, with hashes over the uncompressed bytes. `commands.md` lists the substantive commands and every nonzero exit. Audit-helper failures are preserved and distinguished from experimental failures. The initial E4 order mistake is saved in `new-verification/retained-recount-attempt1.json` and corrected by using the exact projected corpus, not by editing evidence.

`prior/prior-report.md` and `prior/prior-audit.json` reconstruct the prior offline report from conversation context. The earlier lost raw logs were not recovered. The new replay and hash receipts stand separately.
''')

doc_table = '\n'.join('| `' + Path(x['path']).name + '` | ' + str(x['bytes']) + ' | `' + x['sha256'] + '` |' for x in d['documents'])
binding = d['path_only_claims'][0]
write('manuscript-review.md', f'''# Review of D's current manuscript and supplement

**Finding:** No material E3/E4/E5 count or scope contradiction was identified in the reviewed amendment. The draft and supplement correctly retain the unresolved role/admission limits, expanded C non-execution, source distinctions and no-pooling rule. One claim-map binding remains incomplete: C16 is path-only. This is a bounded technical review, not full E1–E5 or scientific/clinical acceptance.

## Exact reviewed documents

Root: `/home/agent/cm01-d/rcagent/{P}/manuscript/`.

Checkout HEAD: `{d['HEAD']}`. **These amended working-tree bytes differ from the original manuscript bytes at HEAD.** All five were unchanged during the binding check. Review applies to the hashes below; later edits need their own disposition.

| File | Bytes | SHA-256 of reviewed bytes |
| --- | ---: | --- |
{doc_table}

## Review against retained observations

| Topic | Current text and audit finding | Disposition |
| --- | --- | --- |
| Original E3 | 12/12 plugin, 12/12 corrected pypedigree, 8/12 ped_draw; three failures and one timeout case; tool-specific rendered-edge endpoint disclosed | Consistent with recount. The denominator is 12 case templates / 13 family-ID instances, not 12 universally independent families |
| Integrated E3 | 12 rcagent cases / 36 attempts; original comparators unchanged; different source/timings distinguished | Consistent; do not pool |
| Expanded C | 30 planned slots / 90 attempts / 260 cells; zero admitted holdouts; no new execution | Correctly remains preparation; not completed E3 |
| Integrated E4 | 86 = 54 + 2 + 30; 48 numerical checks in five supported cases; sixth unsupported | Consistent. PM-A03 30-check embedded/separate object counted once |
| B analytical route | Separate 7-family / 221-cell / 1189-transmission development result and source | Correct separation in text. This review only checked its cited report bytes; did not recompute B results |
| E5 counts | 26/26 per condition, 78/78 overall, 0/51 critical, 24 ceiling cells; no population interval/equivalence claim | Consistent with independent stored-response recount and full stable JSON parity |
| E5 roles | Missing distinct adjudicator session/model and unresolved three-blinded-scoring-submission contract explicitly stated | Correct limitation; temporal separation alone is insufficient identity evidence |
| E5 admission/lineage | CM01.9/10, execution slot and complete cross-corpus separation missing; no demonstrated duplicate asserted | Correct limitation; acceptance remains open |
| E5 modality/confidence | 16 image-use attestations, no independent raw trace, unknown configuration, null confidence | Correct conditional interpretation |
| Receiving qualification | Historical 625 remains tied to its source; later A receiving is separate | Keep D's reported 631 tests (six additional release tests) and fresh type passes in the receiving supplement; not verified by this audit |

The manuscript's D-replay paragraph currently states aggregate stdout parity and leaves later object comparisons to the receipt audit. That statement is accurate. This sidecar now adds the stronger result: all primary score content matches, with only the analysis timestamp and new freeze hash changing. No manuscript edit was made by this reviewer.

A first closing check detected a concurrent manuscript change. The original review snapshot and nonzero closing receipt are retained. The bounded follow-up reviewed the changed B patch-applicability qualification and release asset wording; neither changes the E3/E4/E5 counts or resolves the open role/admission requirements. The table above identifies the updated reviewed manuscript. That review does not independently verify the B applicability run or current live release state.

## C16 evidence-map completion

The current map has **16 claims, 39 hash-bound artifact rows, and one additional path-only row**. All 39 artifact hashes/sizes pass. Its CSV has 40 rows and its Markdown has 16 claim rows; both agree with the JSON. C16 currently has `artifacts: []` plus `repositoryEvidencePath`, so it is not covered by a statement that every claim has a hash-bound artifact.

The exact copied C16 handoff is:

- Repository-relative path: `{binding['path']}`
- Programme-relative artifact path: `{binding['proposed_programme_relative_artifact_path']}`
- Bytes: **{binding['bytes']}**
- SHA-256: `{binding['sha256']}`
- Matches pinned C `{binding['pinned_C_revision']}`: **yes**.

`c16-proposed-binding.json` provides the ready-to-apply entry. Applying it to shared manuscript files remains D's integration action. The finding concerns traceability, not a changed numerical conclusion or a new execution.

## Remaining acceptance boundaries

The current amendment explicitly leaves full PM-R01/PM-R02 / CM01.12, expanded comparator admission/execution, generated/stress breadth, compatible A/B receiving, and current hosted/resource qualification open. The known 78 correct responses cannot retrospectively create a different adjudicator, pre-execution isolation or admission. Preparation and post-primary audits are not fresh held-out observations. None of this report establishes clinical or scientific acceptance.

Machine-readable detail: `new-verification/current-manuscript-review.json`; combined audit: `audit.json`; exact commands and failures: `commands.md` and `new-verification/commands.jsonl`.
''')

remote = {'receiving_commit':d['HEAD'], 'publication_basis':d['remote_publication_basis'],
          'research_files':d['preserved_research_manifest']['checks'], 'C16':binding}
write('remote-evidence.json', remote)
chosen = [E + '/evidence/' + x for x in ['e3-composite-receipt.json','e3-case-table.csv','e3-v1b-interrupted-raw.zip','e3-v1c-raw.zip','e3-v1d-raw.zip','integrated-applicability-v1.json','integrated-applicability-v1-raw.zip','integrated-e4-v1/projection-receipt.json','integrated-e4-v1/numerical-receipt.json','integrated-e4-v1/genomics-identity-receipt.json','frozen-implementation-inputs.bundle']]
chosen += [F + '/' + x for x in ['primary-freeze.json','primary/analysis.json','original/R01.json','original/R02.json','original/R03.json','original/submissions-freeze.json','original/admission.json','adjudication.json','independent-review/E5-independent-results-review.json']]
by_path = {x['path']:x for x in remote['research_files']}
remote_rows = '\n'.join('| [' + rel.removeprefix(P + '/') + '](' + by_path[rel]['github_url'] + ') | `' + by_path[rel]['actual']['sha256'] + '` |' for rel in chosen if rel in by_path)
write('remote-evidence.md', f'''# Fixed-commit evidence pointers for D receiving

D reports preservation of 723 original paths on draft PR395 at **`{d['HEAD']}`**. This reviewer verified **100/100 research-manifest files**, including raw archives, against exact Git objects in the local copy of that commit. This is a subset-specific object verification, not an independent recount of all 723 paths or a new GitHub status read. The full set of 100 exact repository paths, byte counts, SHA-256 values and fixed URLs is in `remote-evidence.json`.

The amended working-tree manuscript is separately identified in `manuscript-review.md`; do not substitute the older manuscript at the preservation commit for those reviewed amendments.

The following link labels are relative to `{P}/`. Each URL includes the complete repository path and immutable receiving commit.

| Preserved evidence | Verified SHA-256 |
| --- | --- |
{remote_rows}

C's preparation/late-result handoff has a distinct published source:

[{binding['path']}]({binding['public_url']})

Its current copied content is {binding['bytes']} bytes, SHA-256 `{binding['sha256']}`, equal to pinned local C. The earlier remote C metadata read is preserved as a historical observation in `prior/`; current PR/merge/release status was not refreshed here. No push, PR edit, merge, release or message was sent by this reviewer.
''')

major_labels = ['R004-manifest-hashes','R008-retained-recount','R017-retained-recount-completed','R018-prepare-frozen-e5-score-inputs','R019-e5-frozen-score-replay','R020-e5-complete-json-parity','R032-current-manuscript-binding-completed']
cmdtext = '# Executed verification commands and retained failures\n\nThe authoritative ledger is `new-verification/commands.jsonl`. Each entry records exact argv, cwd, UTC start, exit code, duration and raw input/output locations and SHA-256. Raw streams are gzip-compressed; the ledger hashes their uncompressed bytes. Heredoc bodies are preserved as stdin logs. No source producer was run except the authorised unchanged E5 score analysis over existing responses.\n\n## Principal commands\n\n'
for label in major_labels:
    x = next(v for v in ledger if v['label'] == label)
    cmdtext += f"### {label} — exit {x['exit_code']}\n\n```bash\n{shlex.join(x['argv'])}\n```\n\nCwd: `{x['cwd']}`. Raw stdout: `{x['stdout_path']}`; stderr: `{x['stderr_path']}`.\n\n"
cmdtext += '## All nonzero exits in this new verification\n\n| Label | Exit | Explanation | Raw stderr |\n| --- | ---: | --- | --- |\n'
for x in failures:
    cmdtext += '| ' + x['label'] + ' | ' + str(x['exit_code']) + ' | ' + x['interpretation'] + ' | `' + x['stderr_path'] + '` |\n'
cmdtext += '\nThe first failed recount result and three versions of its audit script are retained under `new-verification/`; the first current-map checker and the first manuscript review/closing receipts are also retained. Nonzero exits include reviewer helper errors and a concurrent working-tree change alert; they are not new comparator, reader or production outcomes. No failed exit is reported as a passed command.\n\nThe pre-reset logs were lost; `prior/` preserves only explicitly labelled reconstruction. Newly created report assembly/final inventory commands appear later in the live ledger than this report-building step.\n'
write('commands.md', cmdtext)

files = ['audit.json','claims.md','manuscript-review.md','c16-proposed-binding.json','remote-evidence.json','remote-evidence.md','commands.md','prior/prior-report.md','prior/prior-audit.json']
print(json.dumps({'reports': [{'path':f,'bytes':(OUT/f).stat().st_size,'sha256':digest((OUT/f).read_bytes())} for f in files],
                  'sidecar_bytes_before_packaging':sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())}, indent=2))
