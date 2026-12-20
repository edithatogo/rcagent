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

## Hosted scan follow-up — 18 December 2026

The initial exact reviewed tree `3a97e3267d37784a012fc5a09f8b31c81926b1b7`
was published as [draft PR #285](https://github.com/edithatogo/rcagent/pull/285),
head `f8e9607430575796da48f67710acc6f2251a29b0`. The hosted
[OpenGrep job](https://github.com/edithatogo/rcagent/actions/runs/50273425478/job/155061262585)
failed with one finding among 100 scanned tool files and zero analysis errors.
Its runner-local JSON was not retained as an artifact, so its exact rule was not
visible in that job log. The workflow and scan scope were unchanged from master.

A local reproduction with the same verified OpenGrep 1.33.1 binary and current
`p/python` WARNING selector returned one finding at the new exporter's manual
SHA-1 calculation of Git blob identities. The selector is floating, so this is
not a claim that the hosted and local rule files are byte-identical. A pre-existing
cached executable had a different digest and was rejected before execution;
the reproducer used the supplier binary matching the hosted workflow's checksum.

The successor compares the measured source bytes directly with the recorded
Git blob using the existing bounded `git cat-file blob` helper. It removes the
manual hash construction and does not add a suppression, change scanner rules,
change coverage floors or change the native producer. Report and database
integrity still use SHA-256. The unchanged source tests and a new line-ending
filter control verify that Git checkout conversion cannot conceal byte changes.

Actual successor validation:

- OpenGrep: 100 files scanned, zero findings and zero analysis errors; exit 0.
- Focused exporter/publication/combination suite: 122 passed under the ordinary
  coverage database and unchanged 90% floor.
- Exporter: 197 positive-hit statements out of 202, comprising 192 full hits,
  five partials and five misses; 85 of 90 branch edges covered. The combined
  metric is 96.58%; the full-hit line fraction is 95.05%.
- The production file SHA-256 is
  `7fd34e77c15dedb7484e2e4a56ae8d1287b41425f61f15311e32b4c0776357dd`.
  The new focused log SHA-256 is
  `7664dc07f096fb48551ec937109617f91ad616e9b4cdeec9c743a65d28ed950b`.

The original 121-test measurement, original source review and failed hosted
scan remain historical evidence. Successor review, supported hosted gates,
provider/source correspondence and receiving-master qualification are still
required. No failed run is relabelled and no estate count is added here.

## Windows report-path follow-up — 18 December 2026

The original PR #285
[Windows validation job](https://github.com/edithatogo/rcagent/actions/runs/50273424818/job/155061261214)
completed with 60 failures, 6,528 passes and 337 skips. All 60 failures were in
the new exporter test file. The first positive export rejected the source-file
inventory, and several mutation tests raised `KeyError` for POSIX fixture keys.
The Windows JSON and database were not retained: the retention step was skipped,
and the available run artifacts contain the other lanes. The historical raw
Windows keys therefore remain unobserved.

Pinned coverage.py 7.15.2's `relative_filename` implementation removes the
working-directory prefix while preserving the native separator, and its Python
JSON reporter returns that name unchanged. A bounded test invoked that actual
supplier function with Windows `ntpath` operations and an isolated relative
directory. It changed only the existing real fixture's JSON path representation;
all measurements and non-file metadata remained identical. The predecessor then
reproduced the inventory rejection: one failed test and nine passing negative
controls. This is supplier-backed Linux emulation, not an observed Windows run
or proof of the unavailable historical path bytes.

The repair admits a single unambiguous native relative-path syntax, then maps it
to Git's POSIX paths before validation. Absolute, drive-relative, rooted, UNC,
traversal, noncanonical, mixed-syntax and duplicate-alias paths remain rejected.
The public JSON reader and direct normalisation API apply the same admission;
test mutations use that reader to address canonical keys on every host.
Source/configuration Git-blob checks, database correspondence, statement and
branch validation, complete source inventory and the single isolated publisher
remain unchanged. The valid Windows-shaped fixture produces byte-identical XML
and the same receipt as its POSIX representation.

The focused exporter/publication/combination suite passes 132 tests under the
unchanged 90% floor. Actual exporter measurement is 220 statements: 210 full
hits, five partials and five misses, with 93 of 98 branch edges covered.
The combined metric is 96.86%; the full-hit line fraction is 95.45%.
The original hosted Windows failure, unavailable historical raw artifacts,
failing emulation and successful local measurement remain separate receipts.
Fresh supported hosted Windows, the complete native matrix and exact
provider/receiving-master qualification remain required. No gate, platform lane,
source scope, clinical/model claim or estate acceptance count changes here.


## Receiving-master acceptance and default-branch follow-up — 18 December 2026

[PR #285](https://github.com/edithatogo/rcagent/pull/285) is received through the
ordinary protected merge as `cdf61824ffb6476a45c622a66e485c857fc134ac`, preserving
the reviewed tree `dd1503fd7a6fa75dab6e31739cebde877ff64de3`.
[Receiving Quality run 50282909968](https://github.com/edithatogo/rcagent/actions/runs/50282909968)
passed all ten jobs. Linux Python 3.11 and 3.15 each passed 6,936 tests; macOS
passed 6,915 with 21 skips, and Windows passed 6,599 with 337 skips. These are
repeated platform measurements, not a sum of unique tests. The required union of
all four native branch databases measured 95.35745857929108% against the unchanged
90% combined floor.

The exact two-member publication artifact, ID `17221392191`, contains the
source-bound report and receipt. Its XML SHA-256 is
`cfd2a0fd6ea800d411ad7efc79218a5f2711cbff145f613664aed91623a48896`.
The provider's single retained report is byte-identical, with an empty network
inventory. All 150 configured Git modules are represented in the source
inventory; three have no executable lines, leaving 147 provider files. Of
25,585 lines, 23,987 are fully covered, 707 partly covered and 891 missed. The
provider's 93.75% full-line result is distinct from native combined line/branch
coverage. Its 4,741 branch positions are distinct from 9,482 native branch edges.
The genuine `codecov[bot]` status, ID `61979123387`, is successful on this exact
master revision; its 95.45% patch result is a separate diff measurement.
[The processed report](https://app.codecov.io/gh/edithatogo/rcagent/commit/cdf61824ffb6476a45c622a66e485c857fc134ac)
provides the provider-side result.

The owner-retained canonical receipt has SHA-256
`58f01e0913cc69078686faf4756ae230e3cee38cef0d897d6e1bf10293d83f24`;
its independent review has SHA-256
`32316123a2eea8ba9e565b24331bbf856528963aa99b15ad22284425f1ce8b8f`.
The final PR head and tested merge had no observed genuine provider status;
that cause remains unknown. Receiving success does not retroactively qualify
the PR status. The dedicated Offline AI job was queued and unexecuted, outside
the four observed required contexts. No completed scan or all-checks-green
claim is made for it. The old mixed report, local socket-denied failures and
both hosted Windows failures above remain preserved.

### Observed default-branch discrepancy

A later read-only observation found the provider repository API declaring
`branch: main`, `active: true` and `activated: true`, with no default totals,
while Git's actual default is `master`. The authenticated repository listing
separately displayed `Deactivated`. The observation receipt has SHA-256
`73a06ed8b54cdf67a184b47d7150cf17dab9c270cc7e38171c4dc0b01e06384f`.
This discrepancy does not invalidate the exact processed master report above,
and its cause has not been established.

[Codecov's documented default-branch setting](https://docs.codecov.com/docs/codecov-yaml#default-branch)
allows the repository YAML to select the branch used for cached configuration
and initial dashboard display. This bounded successor adds `codecov.branch:
master`. All other Codecov settings, workflows, native commands, scopes, floors,
permissions, dependencies and protections remain unchanged. It reconciles this
existing Track 13 evidence without creating another rollout owner. PR #273 keeps
ownership of `pyproject.toml` and `uv.lock`; PR #286 owns its separate workflow
pin update.

Configuration validation and the three-role review precede publication. Actual
supported hosted checks and ordinary protected merge are required, followed by
fresh observations of the receiving report and provider default. The declaration
is not evidence that the UI mismatch is repaired. It adds no newly qualified
estate scope and no model, clinical, research, release or deployment acceptance.
Rollback removes the single `codecov.branch` key; the dated receiving evidence
and historical negative observations remain retained.
