# Cognitive autopsy: local temporal generation

## Purpose and scope

This Track 12 continuation connects the D3 comparison received through
[PR #278](https://github.com/edithatogo/rcagent/pull/278) to a separately frozen
local neural task. It reuses the exact historical native loader and the existing
exclusive process runner. The new code projects permitted inputs, parses
complete answers and binds raw execution records to the comparison.

The development material is the previous **14 authored scenarios in one shared
template family**. Their reference answers were already visible during
engineering. They are neither 14 independent cases nor a held-out evaluation.
All scenarios receive fresh observed execution status, including four whose
previous demonstration predictions were deliberately assigned failure states.
No HDC, MedEinst or other clinical dataset rows are used in this model exercise.

## Frozen execution contract

The [protocol](frozen/protocol.json), [settings](frozen/settings.json) and
[process plan](frozen/run-plan.json) bind the exact task and source artifacts.
The plan fingerprint is
`sha256:36a91ba90f77385ba187194b10ae1a5d1a21c98be814a2de6498795481471d23`.

| Item | Frozen value |
|---|---|
| Candidate | Qwen/Qwen3.5-0.8B |
| Revision | `2fc06364715b967f1860aea9cf38778875588b17` |
| Runtime | Torch 2.14.1+cpu; Transformers 5.23.0; tokenizers 0.23.3; safetensors 0.8.0; psutil 7.2.2 |
| Execution | CPU bfloat16, eager attention, four compute threads, no quantisation or training |
| Decoding | Greedy, thinking disabled, one return, terminal EOS required |
| Input/output limit | 2,048 input tokens; 192 newly generated tokens |
| Observed prepared inputs | 626–815 tokens; no truncation |
| Process roster | Five sequential processes, at most three cases each, once per plan |
| Time/resource controls | 120 seconds per process; sampled 4.5 GiB RSS ceiling; 4 GiB available-memory check before model loading |
| Model artifacts | 12 public files, 1,769,978,895 bytes; every size and SHA256 matches the historical pin |

The optional runtime has a separate hash-locked 44-distribution environment.
Project dependencies remain unchanged. Weights and runtime files are outside
the repository. [Setup readiness](setup/readiness.json) distinguishes artifact
acquisition and import checks from model loading and inference.

The producer sees only visible event assertions, clock summaries, asserted
relations and query endpoints. References, case families, excluded outcomes,
case metadata and whole-manifest identity do not enter model messages. Each
case has a fresh conversation. The hidden-outcome pair has identical messages;
the admitted-amendment pair has different messages.

## Execution and evaluation

The independently reviewed plan was executed once. The
[execution receipt](observed/receipt.json), [complete execution ledger](observed/execution-evidence.json)
and [comparison](observed/evaluation.json) retain every slot and raw output.

| Observed state | Count | Interpretation |
|---|---:|---|
| Process invocations | 5 | All five frozen workers were invoked |
| Pre-load memory failures | 3 processes / 9 case slots | The unchanged 4 GiB available-memory gate stopped loading |
| Bound generation calls and retained returns | 5 / 5 | The two remaining workers loaded the pinned model and returned tokens |
| Invalid case responses | 5 | Each returned `{"query_id": "q1"}`, omitting the answer envelope and order |
| Completed candidate cases | 0 | No neural answer met the frozen output contract |
| Abstained / timed-out cases | 0 / 0 | Invalid output and memory failures are not recoded as abstention |

All five responses ended with the required EOS and contained nine generated
tokens. This was an incomplete-answer failure, not token-budget truncation.
No retry, generated-text repair or prompt change followed the result.

The rules match all 13 author-specified determinate targets and leave the one
unknown target unknown. Both neural comparison arms answer zero determinate
targets; there are no valid neural claims for the symbolic checker to retain
or reject. Therefore this run demonstrates **no neural benefit and no measured
incremental verifier benefit**. The candidate remains unqualified for the task.
These development results do not estimate clinical or independent-case accuracy.
The outcome-pair output invariance and amendment sensitivity remain unmeasured:
their corresponding model attempts failed or returned invalid answers. Zero
overclaims in these circumstances cannot establish safe model abstention.
The [independent post-execution review](setup/post-execution-review.json)
reproduced every input token array, all five output decodes, both loaded model
identities and the complete comparison without invoking the model again.

`execute.py` invokes the existing `tools.document_run` supervisor. `evaluate.py`
verifies frozen artifacts, supervisor observations, native model/profile and
decoding identities, case/message bindings and exact retained-token decoding.
It reuses the historical evaluator's strict replay helper with the new parser.
It does not repair generated text or replace a wrong answer with a rule answer.

The three comparison arms are the existing rules, the same neural candidate
answers, and those answers retained or withheld by symbolic temporal support.
All planned slots remain in the denominator. A batch timeout, missing receipt,
malformed response or unsupported assertion stays visible. Invalid output is
not reported as a safe abstention. Separate counts identify process invocation,
generation-call starts, returned token records and admitted answers.

The comparator's `model_executed:false` and `provenance_verified:false` fields
remain unchanged: the comparison API does not authenticate execution. The
separate source-bound worker/supervisor receipts provide local execution
evidence, with their stated limits.

## Review and fault discrimination

[Independent source review](setup/pre-execution-review.json) and the
[55-artifact frozen-plan review](setup/frozen-plan-review.json) preceded model
execution. Four issues were addressed:

- The historical network filter is per-thread. The new wrapper installs it
  while only one kernel thread exists, before the watchdog or runtime threads.
  Real subprocess probes exercise inheritance and reject pre-existing threads.
- Model receipts must match the complete frozen generation configuration,
  including sampling, token limits, EOS/PAD and beam settings.
- Returned-token counts require the correct case/view/model/message bindings;
  completed candidates also require an observed bound return marker.
- A property test now caches its immutable admitted fixture and deep-copies it
  per example, avoiding repeated fixture construction. Its input domain and
  200 ms deadline remain unchanged; the observed timing failure is retained.

The new generation module has 120 focused tests with 100% statement/branch
coverage. The three cognitive-autopsy modules pass 239 tests with 99.34%
combined statement/branch coverage; the [receiving receipt](setup/focused-validation.json)
and [log](setup/focused-validation.txt) preserve the measurement. The model-free
`replay_check.py` adds receipt fault discrimination for these execution paths.
All 11 existing non-pytest repository gates passed, including zero-debt typing,
security, repository contracts and seven deterministic benchmark cases.
The initial one-decorator formatting failure and its correction are retained.
Hosted full-matrix checks remain a separate receiving requirement.

The first hosted profiling job exhausted its five-minute budget after compiling
NumPy and Scalene for Python 3.15.2. Its workload finished, but the measurement
validator and artifact upload did not run, so that attempt is not a passing
profile. The [receiving repair](setup/hosted-ci-repair.json) restores only this
job to the Python 3.12 runtime already specified in `CONSTRAINTS.md`, for which
the unchanged lock contains binary wheels. The full validation matrix, workload,
measurement requirements and five-minute profile budget remain unchanged.
The frozen model experiment is unaffected; final hosted acceptance is recorded
in [PR #279](https://github.com/edithatogo/rcagent/pull/279).

The initial Python 3.11 suite also reported `git_unavailable` before an existing
source-drift assertion. The unchanged Git guard fails closed on an OS error or
timeout; the hosted assertion did not expose which occurred. A focused local
Python 3.12 reproduction passed all 35 tests. No guard, accepted error or timeout
was changed; the final-head Python 3.11 full suite remains required.

## HDC source correction

The [metadata-only inventory review](setup/hdc-inventory.json) found no admitted
HDC case-text and temporal-annotation snapshot. Public Hub and source-repository
heads remain unchanged. The August 2026 release's HDC count of two and completed
backfill label use a raw asset hash identical to the synthetic parser listing.
Those claims therefore do not demonstrate acquisition of real HDC cases.
The component dataset register now preserves this conflict explicitly.

No clinical or private dataset content was read. Existing ethics approval is
carried forward. The remaining source dependency is an exact usable case-text
and annotation snapshot, not a request to approve the same study again.

## Reproduction and limits

Install the separate pinned runtime from `setup/requirements.lock` and acquire
the exact public artifact inventory. Run `prepare.py` with the model directory,
acquisition receipt and new external `--work` and `--freeze` directories. Then
review the new freeze before invoking `execute.py --freeze ...` and
`evaluate.py --freeze ... --output ...`. Preparation and outputs refuse existing
identities. A new machine/path requires a newly prepared plan; the retained
process plan is an exact record of this workspace, not a portable executable.

Temporal support does not establish clinical truth, actual clinician awareness,
cognition, causality or culpability. This study does not qualify an HDC cohort,
independent-family performance, a clinical capability or a consumer target
device. Socket denial and memory sampling are explicit controls, not a general
process sandbox, tamper-resistant attestation or hard memory containment.
