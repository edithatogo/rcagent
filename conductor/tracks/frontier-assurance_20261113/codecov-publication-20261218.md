# Codecov publication integrity — 18 December 2026

## Existing report and qualification hold

This Track 13 / FA04 increment follows repository-standards issue #3. Read-only
inspection observed master `d3dfea5cb687b0415a258e933d57f97849bd468d`, associated with
the already merged documentation PR #284. It did not implement or merge that work.
The [existing Quality run](https://github.com/edithatogo/rcagent/actions/runs/49908177841)
passed its nine jobs. Its Linux/Python 3.15.2 producer ran 6,846 tests successfully
and uploaded with OIDC. Codecov processed 134 files / 24,011 lines and issued a
genuine successful `codecov/patch` status at that exact revision.

That status does not resolve the source/report discrepancy. The upload contained
both the current `coverage.xml` and the tracked historical
`evaluation/results/cognitive-autopsy-neural-20261216/setup/focused-coverage.json`.
The latter's exact Git blob is `8f7018d6f1a50cbd0ab155effc6b7d70401fa7d4`.
The current XML and the historical JSON both mark
`tools/cognitive_autopsy_comparison.py` lines 60 and 241 and
`tools/cognitive_autopsy_datasets.py` line 315 partial, with the same missing branch
edges. The processed map marks all three full. The provider's internal merge or
parser mechanism has not been independently reproduced; automatic discovery of
the extra report and the contradictory states are directly observed.

The XML declares 25,365 executable lines but contains 24,418 class rows. The
provider retains 24,011 rows; seven XML classes are absent, including ambiguous
basename paths. The later combined-matrix XML artifact is a separate measurement
and was not the uploaded report. All 134 processed files and their line positions
were checked against exact Git source, but RCagent remains outside the qualified
estate count until the discrepancy is repaired and receiving evidence is verified.
The separate Offline AI security run was cancelled, not a completed scan.

## Bounded source change

The native capture configuration, locked dependency files, strict typing baseline,
four platform/Python inputs, native validation commands, mutation/profile gates
and 90% coverage floors are preserved. The provider source changes from the old
single Linux lane to the **already-required combined four-lane execution union**.
These percentages must not be presented as a like-for-like improvement.

The combined job emits fresh coverage.py JSON, which retains full source paths.
The exporter requires every tracked authored Python file in the six configured
roots, binds source/configuration bytes to the tested Git revision and checks
execution and branch states against the same combined database. It retains empty
and unexecuted files. The canonical XML, database hash and source/report receipt
are transferred as one exact artifact.

An isolated data-only publisher verifies the artifact and receipt without a
checkout, source execution or dependency installation. It alone receives OIDC
permission. The pinned action/CLI upload one explicit report from an empty
directory with discovery, file fixes and plugins disabled; failures are fatal.
The actual tested SHA is preserved for PR merge refs and default-branch runs.
The original historical research report and all existing research/native-model
qualification statements remain unchanged.

## Validation and remaining acceptance

Failure-first workflow checks reproduced the original report-discovery,
same-job authentication and missing-artifact-boundary defects. A corrected
preservation control confirmed the existing native gate commands and matrix.
Real pinned-coverage fixtures reproduce basename collapse and partial branches;
the exporter preserves both full paths, ignores an unrelated historical decoy
and rejects changed source, false execution/counters and database disagreement.
Tests execute the actual inline publisher verifier against valid and tampered
artifacts. A real-report check also found coverage.py 7.15.2's virtual EOF
exclusions for Protocol/ellipsis source. Only the exclusion set may contain that
one extra token, and it must still equal coverage.py's authoritative analysis.
Executable and emitted lines remain within the physical source. A real Protocol
fixture failed before this correction; invented EOF and generated exclusion
claims remain rejected.

The initial local candidate `e48608518cc15f3ecc04406a39e8f44f4584b7d2` ran the
documented full gate with pinned uv 0.13.8 and Python 3.15.2. Its pre-test gates
passed, but the complete command **failed**: 6,843 tests passed, 11 skipped and 52
failed in the existing Unix-socket transport/session group. The workspace denied
AF_UNIX operations. The unchanged 90% floor passed at 93.98%; that percentage does
not turn the failed native run into a pass. The socket-dependent tests remain
enabled, and no alternate launcher or exclusions were introduced.

That initial collection also exposed **0/203 measured exporter statements**:
its tests had run only in children. The tests now call the public exporter API
under the ordinary parent collector and compare its exact report/receipt bytes
with a separate real CLI execution. Synthetic coverage capture stays in its own
child/database. Each API exercise restores the caller's analysis directory and
asserts that the active collector was not replaced. The final focused run uses
the repository's ordinary default data-file behavior, passes all **121 tests**,
and measures the actual exporter: 198/203 positive-hit lines, comprising 193 full
hits and 5 partials, with 5 misses; 85/90 branch edges; 96.59% combined coverage.
The full-hit line fraction is 95.07%. These are local producer measurements,
not a provider-issued patch result. Both the raw database and JSON contain only
the intended exporter source, with no synthetic fixture paths.

| Additional local check | Observed result and boundary |
| --- | --- |
| Source typing, lint and formatting | Ruff, format, ty and strict basedpyright pass; zero new allowance. The last test-only change replaces a deprecated context-manager return annotation; its function body is unchanged and static checks pass. |
| Original native preservation | All original job commands, four inputs, dependency files, research JSON, capture configuration and 90% floors remain unchanged. Only the old inline upload/OIDC location is replaced; the redundant new `actions: read` permission was removed. |
| Real-report export and artifact verifier | The repaired exporter validates the retained initial candidate's exact Git tree/database: 150 files, 25,568 executable lines, 24,341 positive-hit lines and 8,590/9,474 branch edges. The actual data-only publisher verifier accepts that two-file artifact from an empty directory. This validates a failed, single-lane predecessor measurement; it is not a successor full run or a four-lane result. |
| Official skill conformance | Pass with pinned validator revision `69ef37e9424c0a7ea9dd2293b559e43ec8176379`; the current upstream change was outside monitored specification/validator/guidance paths. This check's source is unchanged. |
| Release-boundary mutation | All 16 unmodified release tests pass. The unchanged two-worker mutation invocation fails when its forkserver requests an AF_UNIX socket; no mutation score or result-gate pass is claimed. |
| Synthetic profile | The unchanged Python 3.12.16/Scalene command and measurement gate pass for 300 real synthetic round-trips, with positive CPU/memory measurements. This is instrumentation evidence, not a latency budget or clinical workload. |

Windows fixture bytes are now preserved through fixture-local
`core.autocrlf=false`; a CRLF/global-autocrlf control rejected the old fixture and
passed after the correction. Production Git-blob binding remains strict. Earlier
fixture, typing, low-measurement and local measurement-harness failures are retained.
In particular, a task-only `COVERAGE_FILE` override redirected two legacy fixture
combines during an intermediate attempt; it was removed to restore the ordinary
repository behavior, with no legacy test or capture-policy change.

Final three-role agent review is bound separately to the frozen candidate:
implementation correctness; privacy/security and unsafe use; evaluation/source/
claim integrity. Actual final-head and receiving-master hosted results must still
prove every native gate, the single intended upload, exact measured source,
line and partial-state agreement, and the genuine provider-issued status.
Neither focused measurement nor source review waives those gates. The failed
initial full run is not relabeled as a successful successor run.

This is software engineering coverage only. It supplies no clinical, legal,
operational, dataset, model, device or whole-track qualification, and does not
alter the frozen native consumer's research admission or execution state.
