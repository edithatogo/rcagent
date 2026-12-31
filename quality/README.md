# Strict quality harness

The harness combines different failure detectors, with explicit scope and
bounded runtime. It does not claim clinical validity, zero hallucinations,
runtime type safety for every dependency, or independent model agreement.

The current [typing completion receipt](typing-completion-verification-20261114.json) and
[Conductor explanation](../conductor/tracks/frontier-assurance_20261113/typing-completion-evidence.md)
record the final 3,198 diagnostics removed, zero empty-baseline diagnostics across
all 153 Python files, empty debt allowances, checked raw-input boundaries and an
explicit `Any` ban. Their verification sections distinguish local measurements,
hosted acceptance and historical study identity.
The [producer/admission receipt](typing-producers-verification-20261114.json)
retains the prior 1,233-diagnostic reduction and twelve boundary regressions.
The [native-contract receipt](typing-native-verification-20261113.json) retains
the prior 592-diagnostic reduction and nine enum/hashability repairs.
The [process/session receipt](typing-contracts-verification-20261113.json)
retains the prior 989-diagnostic reduction and corrupt coverage reader cleanup;
the [first receipt](typing-verification-20261113.json) preserves the initial
reduction and Windows/combined-coverage correction.

| Check | Enforced behavior | Remaining limitation |
| --- | --- | --- |
| Locked uv environment | Exact direct and transitive dependencies; Python 3.14 floor plus Linux/macOS/Windows 3.15 matrix | A lock is reproducibility, not a vulnerability or provenance guarantee |
| Ruff + format | Broad correctness/style families, unused suppressions, debugger checks and deterministic formatting | PT011 legacy rejection-matrix exception; not all optional style rules are useful gates |
| ty + basedpyright strict | Two static engines; zero diagnostics and allowances; explicit `Any` is an error | Checked types do not replace runtime validation, behavioral tests or dependency review |
| Bandit | Production tools and the CXR, observation-chart and spirometry evidence adapters; all severities/confidence levels; narrow reviewed exceptions | Static patterns cannot prove authorization, privacy or runtime isolation |
| Vulture | Fail findings at 80% confidence | Dynamic entry points need manual interpretation at lower confidence |
| pytest + Hypothesis | Deterministic regressions, generated adversarial report invariants; 90% branch-enabled coverage on Linux/macOS and the complete combined matrix | Windows supplies functional results and branch data to the combined gate; coverage alone does not prove assertions useful |
| pytest-gremlins | 100% real kills for the public release admission boundary; raw verdict gate | 24 current mutants in one module; other boundaries remain planned |
| Scalene | Real CPU/memory profile of a synthetic validation/hash workload; validated artifacts | Platform-specific sample; performance budgets need repeated measurements |

The [frozen-source Bandit review](frozen-source-bandit-review.md) explains two
exact B603 exceptions outside the current descendants of source files consumed
by the historical prospective protocol. Their reviewed current baseline and
source hashes are enforced before scanning. New runtime profile identities
separate current engineering from the protocol, its original source/review and
its failed outcome; this quality work does not create a new study declaration.

## Commands

### Codecov report publication

The provider report is exported from the **complete required matrix**, after all
four branch databases pass `tools.coverage_inputs`, combination and the unchanged
90% gate. Capture settings and each platform's native validation commands remain
unchanged. The older Linux/Python 3.15.2 upload and the new matrix report measure
different execution unions; percentage movement between them is not a like-for-like
coverage improvement.

`coverage json` retains the full source paths that the existing multi-root XML
export could collapse to basenames. `tools.coverage_report` checks the fresh JSON
against the same combined database with coverage.py's source and branch analysis.
Every tracked Python file in the configured six source roots must appear, including
unexecuted and empty files. Git blob identities, the measurement configuration,
executable lines, execution states, branch counts and summary totals must match.
The resulting canonical XML and receipt bind the report digest to the actual
tested checkout SHA. The existing combined XML artifact remains available as a
separate native diagnostic; it is not the publication input.

Only this two-file artifact enters the OIDC publisher. That job has no checkout or
repository-code execution. It downloads the producer's exact artifact ID, requires
digest verification, validates the report/receipt data and publishes from a new
empty directory. Report search, file fixes and plugins are disabled, the Codecov
action and CLI are pinned, and upload errors fail the job. Authenticated fork PR
uploads are excluded. A PR merge-ref measurement retains its merge SHA; it is not
relabeled as a PR head.

The 18 December investigation found that the old automatic search also uploaded a
committed historical research report. Three partial lines became provider full
hits, and some XML source paths were ambiguous or omitted. Those original reports
and research receipts remain unchanged. The
[Track 13 repair record](../conductor/tracks/frontier-assurance_20261113/codecov-publication-20261218.md)
separates that failed qualification from the new candidate. Source tests alone do
not establish hosted ingestion: acceptance requires the actual producer artifact,
OIDC upload, processed per-file/line/partial map and a genuine provider status at
the exact receiving revision.

### Native validation commands

```bash
python -m pip install uv==0.13.8
uv sync --locked --extra validate --extra test --extra lint --extra assurance
uv run --no-sync python -m tools.full_validation

# Before interpreting mutation scores, the unmodified suite must pass.
uv run --no-sync python -m pytest tests/test_release_admission.py -q
uv run --no-sync python -m pytest tests/test_release_admission.py -q --gremlins --gremlin-targets=tools/release_admission.py --gremlin-no-coverage-filter --gremlin-report=json --gremlin-workers=2 --gremlin-mutant-timeout=10 --gremlin-coverage-timeout=60 --strict-pardons --max-pardons=0
uv run --no-sync python -m tools.quality_gate mutation coverage/gremlins/gremlins.json

# Scalene's native memory instrumentation is scoped to Linux/macOS. CI uses Linux.
uv sync --locked --extra validate --extra profile
mkdir -p quality-artifacts
uv run --no-sync python -m scalene run -o quality-artifacts/scalene-profile.json tools/profile_workload.py > quality-artifacts/workload.json
uv run --no-sync python -m tools.quality_gate profile quality-artifacts/scalene-profile.json --workload quality-artifacts/workload.json

# The existing official skills-ref revision and all dependencies are locked too.
uv sync --locked --extra validate --extra test --group conformance
uv run --no-sync python -m tools.run_skill_conformance --output skill-conformance-receipt.json
```

Each `uv sync` selects a complete environment for that job. Re-run the full
development sync before using the local full-validation command after profiling.
The project follows the [Repository Standards Python runtime support policy](https://github.com/edithatogo/repository-standards/blob/main/docs/dependency-version-policy.md): support the current stable Python minor (N) and the immediately preceding stable minor (N-1). As of this migration, the floor is 3.14 and the current line is 3.15. Review the policy when a new stable minor is released; do not advance the floor based on a prerelease or without qualifying the replacement matrix. Historical runtime and research receipts remain bound to their original interpreters and bytes.

The supported runtime floor is distinct from Ruff's established `py311` syntax
and formatting profile. Keep that profile during the runtime migration:
changing it would rewrite existing, sometimes digest-bound source without
changing the runtime support contract. The complete Ruff rule set and format
check remain enforced; basedpyright checks Python 3.14. Modernising source
syntax is a separately reviewed change, with affected evidence requalified.

The historical DM03 native-v1 offline adapter binds its exact dependency
declaration and lock. Its regression tests retrieve the complete frozen source
closure from immutable revision `2d15f86719b2380e748a62875e752c988450f5bf`
using existing local Git history in both Quality and Conformance. They verify
that the current runtime dependency inputs are rejected by the old trial and
that the unchanged adapter can replay exact historical synthetic vectors under
the current test runtime. The old manifest, protocol and adapter are unchanged;
this is ordinary engineering compatibility, not a new scientific freeze, native
model run or runtime-route admission. A new prospective DM03 release requires
a separate reviewed identity and dependency closure.

The profile gate checks the expected workload program, positive CPU measurements
and samples in `tools/evidence_core.py`, and actual allocation samples. The
versioned workload receipt must record 300 completed synthetic round-trips,
finite positive wall time and the current fixture's canonical fingerprint.
Unrelated profiles, empty CPU measurements, missing receipts and stale fixture
fingerprints fail; the gate does not impose an unmeasured performance budget.

The existing branch rule requires the check names `validate (ubuntu-latest)`,
`validate (macos-latest)` and `validate (windows-latest)`. The latter two names
remain on their platform jobs. The Linux name belongs to an always-running
aggregate that requires every platform/Python matrix job, mutation job,
profile job and complete-matrix coverage job to succeed. Failed, cancelled or skipped dependencies fail that
aggregate. This preserves the existing required checks while adding the new
Python-floor, mutation and profiling gates without repository-setting changes.

Coverage includes `tools`, `adapters/cxr_evidence`,
`adapters.obs_chart_evidence` and `adapters/spirometry_evidence`, with relative
filenames. Ruff, formatting, ty, strict basedpyright, Bandit and Vulture include
all three optional adapters; no typing allowance is added. The development test
extra supplies their synthetic fixtures without model weights or patient input.
See the [CXR verification record](../conductor/tracks/cognitive-autopsy_20261107/cxr-evidence-20261202.md)
and [spirometry verification record](../conductor/tracks/cognitive-autopsy_20261107/spirometry-dependency-followup-20261202.md).

Every matrix
member uploads its hidden `.coverage` database separately. `tools.coverage_inputs`
requires exactly the four expected artifacts, actual executed branch data and
only current repository source paths before `coverage combine --keep` and the
90% report gate. Windows alone uses `tools.full_validation --defer-coverage-floor`;
test failures still fail that job. No test or source file is omitted to increase
coverage. Corrupt, line-only, empty, missing and out-of-scope measurements are
covered by rejection tests, and real coverage CLI tests exercise mixed Windows/POSIX
filenames and both passing and failing combined percentages.

## Initial observations

The first mutation run killed 20/23 mutants. New regression assertions for an
invalid inventory path type, an invalid hash type/error stage, and the returned
validated inventory killed all 23 without pardons. A generic "hash" error match
had allowed a later hash mismatch to conceal a missing early type guard.

On the local Linux/Python 3.12.14 environment, Scalene 2.4.0 recorded 300 actual
synthetic validation/hash round-trips, 11.955 seconds of profiler elapsed time
and a 5.020 MB reported sampled allocation footprint. This is not process peak
RSS, a clinical workload estimate, or a performance acceptance threshold.
`quality/verification-20261113.json` preserves that initial quality-branch measurement.
The [integrated verification receipt](verification-integrated-20261113.json) and
[Conductor delivery evidence](../conductor/tracks/frontier-assurance_20261113/delivery-evidence.md)
record subsequent repairs, reduced typing debt, the strengthened fresh profile,
dependency integration and the exact limits of local and hosted verification.

The initial full local regression reached 93.25% coverage, but this workspace
forbids Unix-domain sockets; 52 pre-existing socket-dependent failures require
normal hosted runners. Tests remain enabled. Hosted status must be observed
after the combined change is committed and submitted; local checks do not prove
hosted success.

## Primary references

- [uv lock and sync](https://docs.astral.sh/uv/concepts/projects/sync/)
- [Ruff rules](https://docs.astral.sh/ruff/rules/)
- [basedpyright baseline](https://docs.basedpyright.com/latest/benefits-over-pyright/baseline/)
- [Hypothesis documentation](https://hypothesis.readthedocs.io/en/latest/)
- [pytest-gremlins configuration](https://pytest-gremlins.readthedocs.io/en/latest/guide/configuration/)
- [pytest-gremlins verdicts](https://pytest-gremlins.readthedocs.io/en/latest/guide/verdicts/)
- [Scalene source and usage](https://github.com/plasma-umass/scalene)
- [Bandit configuration](https://bandit.readthedocs.io/en/latest/config.html)
- [Vulture confidence levels](https://github.com/jendrikseipp/vulture)

The installed tool help and actual generated reports were checked against the
pinned versions. `pytest-gremlins` is the package name; the Unicode gremlins
scanner in the repository is a separate check. Upstream pytest-gremlins does
not itself fail CI merely because mutants survive, and counts timeouts toward
its displayed score. The small local report adapter closes those specific gaps.
