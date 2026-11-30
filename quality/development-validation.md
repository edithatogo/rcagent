# Development validation and measured CI efficiency

Status: advisory development workflow; not a replacement for acceptance.
Track 13 ([#125](https://github.com/edithatogo/rcagent/issues/125)), FA04/FA05.
Base: `d01ff7241ad555b4228db86f7553ccac3fd19f26`, 30 November 2026.

The existing pytest, Ruff and uv commands already provide focused execution
and test timing. Prefer these native interfaces to a new selection engine
or wrapper. The [engineering constraints](../CONSTRAINTS.md),
[quality guide](README.md), [Conductor workflow](../conductor/workflow.md)
and [full gate](../tools/full_validation.py) retain authority. This document
adds no acceptance exception, new dependency, workflow or permission.

## Development loop (available now)

Run commands from the intended isolated checkout. Install once for the
current reviewed lock and interpreter; resynchronise when either changes.
Use module invocation so the selected checkout supplies the code. Do not
reuse a shared editable environment bound to another worktree.

```sh
uv sync --locked --extra validate --extra test --extra lint --extra assurance
uv run --no-sync python -c "from pathlib import Path; from tools import full_validation; assert full_validation.ROOT.resolve() == Path.cwd().resolve()"
```

| Level | Trigger | Evidence |
| --- | --- | --- |
| L0 | Small source edit | Changed-file Ruff and formatting |
| L1 | Implement or repair one invariant | Direct regression, including observed failure before repair |
| L2 | Complete an increment | Affected consumer, contract and adversarial tests, chosen from actual dependencies |
| L3 | Exact candidate and receiving integration | Existing full applicable locked gates and exact-head hosted evidence |
| L4 | Further assurance | Existing required mutation/profile plus separately approved additional experiments |

### Example: canonical renderer boundary

```sh
uv run --no-sync python -m ruff check tools/interface_actions.py tests/test_interface_actions.py
uv run --no-sync python -m ruff format --check tools/interface_actions.py tests/test_interface_actions.py
uv run --no-sync python -m pytest tests/test_interface_actions.py -q
```

Before publishing the completed renderer increment, include its consumers:

```sh
uv run --no-sync python -m pytest tests/test_interface_actions.py tests/test_evidence_core.py tests/test_heaps.py tests/test_heaps_cli_boundaries.py tests/test_heaps_fixture_design.py tests/test_heaps_profile_contract.py -q
```

This is a specific example from the R01 implementation in
[#208](https://github.com/edithatogo/rcagent/pull/208), not a universal
dependency map. Review actual imports, resources and contracts for each
change. Do not use file-name similarity alone to claim affected coverage.
A failed test can be rerun by its explicit node ID during diagnosis.
An empty or uncollectable selection is not a pass. Local pytest exit status
remains significant; do not suppress or convert failures into success.
Last-failed or name-filtered selections, if used during diagnosis, are
incomplete evidence and never qualify an unchanged or new candidate.

Use full local validation at the phase boundary and when the impact scope
cannot be established. For shared evidence/admission/export boundaries,
schemas, shared fixtures, resource or template files, dependency locks,
test configuration, workflow changes, deletions/renames, or unknown
paths, default to full validation. Markdown and JSON may be executable
resources or evidence contracts; do not assume they are harmless.

```sh
uv run --no-sync python -m tools.full_validation
```

Keep the existing Quality workflow intact: four platform/interpreter
branch databases from the same run; individual Linux/macOS and combined
90% floors; all applicable Windows tests; required aggregate, mutation
and profile; separate privacy, dependency, conformance and security gates.
Never combine old coverage with new source or remove a failing check.
Use focused results only as development evidence. Do not claim acceptance
from a selected suite, from this guide, or from a green stale revision.

## Measure individual tests without adding a plugin

On an ordinary supported runner, with synthetic fixtures only, use the
existing pytest duration reporter. This is a diagnostic command, not
another acceptance check:

```sh
uv run --no-sync python -m pytest --durations=25 --durations-min=0.01 -q
```

For a complete duration inventory use `--durations=0 --durations-min=0`.
For collection comparisons use `python -m pytest --collect-only -q`
under the same locked uv environment. Capture timing alongside the
exact source/lock, interpreter, platform, runner class, collection count,
pass/fail/skip identities, and cold/warm state. Retain only public or
generated synthetic evidence. Do not upload private logs, case data,
working directories or pytest caches. Avoid repeated unchanged full
runs outside a specifically approved timing/parity experiment.

## Hosted baseline: observed, not a performance budget

Three existing successful Quality runs on 30 November 2026 were inspected
through the Actions jobs API; no new run was triggered to get these data.
Seconds are differences between job/step start and completion timestamps.
Aggregate runner time is the sum of nine Quality jobs; elapsed is the span
from first job start to last job completion. Neither includes queue time
before the first job, separate workflows or billing multipliers.

| Quality run | Exact head | Aggregate s | Elapsed s | Locked-install s |
| --- | --- | ---: | ---: | ---: |
| [46380600901](https://github.com/edithatogo/rcagent/actions/runs/46380600901) | `213a986fe0d4d04b017743c03afb60469bcd6df0` | 1031 | 302 | 106 |
| [46382493579](https://github.com/edithatogo/rcagent/actions/runs/46382493579) | `cdb8848a90f98c355a91618aee16c3048848b83b` | 1051 | 324 | 105 |
| [46382040134](https://github.com/edithatogo/rcagent/actions/runs/46382040134) | `148ef42d5108da76b54b199ceb7622a05a01a6ed` | 963 | 315 | 108 |

The four `Run deterministic strict repository gate` step durations
(not pytest-only durations) were:

| Run | Linux 3.11 | Linux 3.15.2 | macOS 3.15.2 | Windows 3.15.2 |
| --- | ---: | ---: | ---: | ---: |
| 46380600901 | 247 | 89 | 182 | 211 |
| 46382493579 | 264 | 116 | 170 | 193 |
| 46382040134 | 189 | 108 | 151 | 191 |

Locked-install time sums seven dependency-install steps, excluding the
pinned uv installation. It is an observed envelope, not a cache-savings
estimate: cache lookup, restore, integrity verification and unavoidable
installation also cost time. Different commits and hosted runners are
not controlled repeats. No individual-test distribution, serial/parallel
comparison, cache-hit measurement or speedup is yet established.

## Ordered qualification queue

1. **Native fast development commands and timing (this document).**
   No additional implementation is needed to use the existing CLI.
   Receiving review is pending; exact-head acceptance is unchanged.
2. **Test-level timing and parallelism.** Collect a complete serial
   timing baseline in a supported environment. Evaluate a reviewed,
   locked pytest-xdist candidate in an isolated experiment: compare
   collected node IDs, results, platform skips, strict xfails, coverage
   and failure discrimination. Investigate shared paths, process/socket
   lifetimes, worker contention, test ordering, and Hypothesis behaviour.
   Compare multiple fixed-revision serial and bounded-worker runs;
   preserve ordinary mutation and profiling gates. No default parallelism
   until equivalent or improved evidence and a measured saving exist.
3. **Dependency cache.** The current Quality workflow and dependency lock
   have incumbent changes in #198/#203/#194/#196 and #204/#205/#206.
   The existing integration owner must receive the cache change serially.
   Prefer uv's maintained cache interface, pinned compatible action or
   existing tooling. Cache package downloads only; no venv, pytest state,
   clinical material, secrets, logs, coverage or evidence. Bind keys and
   trust scope to platform/architecture, interpreter, pinned uv, exact
   lock and relevant dependency group. Require locked sync on hits and
   misses, cold/warm parity and no unreviewed executable or new egress.
   Measure actual restore/save and installation time; do not infer
   savings from the current aggregate timings.
4. **Automated affected-test selection, shadow only.** Evaluate maintained
   pytest-testmon against the full baseline on the same revision. Inspect
   dependency capture for imports, resources, subprocesses, shared fixtures,
   schemas and configuration; no production selection or stale state.
   Compare explicit selected IDs and full outcomes with representative
   benign injected regressions, including indirect non-Python changes.
   Any missed regression, missing/stale graph or uncertain impact defaults
   to full; collect selection cost, missed failures, test reduction and
   runtime with a full denominator. Do not introduce a bespoke selector
   until a demonstrated gap warrants it.
5. **Documentation-only and dependency-specific validation.** Classify
   paths by their consumers, not extension. Qualify shadow path rules
   against complete current-base runs, including docs read by tests and
   dependency changes with indirect consumers. Unknown paths and shared
   changes remain full. No required job is replaced by a skipped job.
6. **Hosted changes and cross-repository reuse.** Only the receiving owner
   may integrate qualified optimisations under the existing review
   contract. Any static-check deduplication must show equivalent
   interpreter/platform behaviour; any acceptance restructuring requires
   a separate approved contract and exact-head/receiving evidence.
   Generalise only measured, qualified changes to repository-standards.

## Handoff and limits

The existing #143 integration reconciliation and #208 renderer repair
passed their Quality matrices; offline-security remains queued and
receiving integration is pending. Do not change those reviewed heads
to add this guide. The candidate owns only this new document and is
queued for the existing integration owner rather than a new active
shared-validation lane. No claim of owner acknowledgement or review
is made. Current constraints and hosted workflow are unchanged.

This session inspected public source and existing hosted metadata, not
a fresh locked checkout. The local executor cannot resolve GitHub for
cloning, and its pytest version is 9.0.2 rather than the project's pinned
9.2.0. Its CLI help confirms duration-reporting options, not locked
qualification. The existing full-run results do not transfer to this
new candidate. No test, dependency, coverage or acceptance behaviour
has been changed. Rollback: revert/remove this document only.
