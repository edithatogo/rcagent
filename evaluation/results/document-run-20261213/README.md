# Reusable synthetic document runner, 13 December 2026

`tools.document_run` provides an exclusive local run identity, a frozen expected
attempt plan, start-before-invoke records and inspection after interruption. It
reuses the repository's existing direct-child capture and private-directory /
exclusive-write helpers. It does not enter the consumed native prospective-study
protocol or modify its attempts, slots or historical results.

## Actual exercise

[observed/exercise.json](observed/exercise.json) records four real synthetic child
attempts. The [plan and raw attempt records](observed/synthetic-run-20261213-01/)
retain argv, an empty explicit environment, hashed executable identity, raw
base64 streams, stream hashes, exit/error details and each terminal disposition.

| Planned attempt | Observed disposition |
| --- | --- |
| Completed child | `captured` |
| Child exiting with code 3 | `failed` |
| Child exceeding its direct timeout | `timed_out` |
| Child exceeding the retained output budget | `output_limited` |

All four results were retained. A second call with the same root/run identity
raised `FileExistsError` before another attempt could start. Separate timing
examples preserve declared completed output when duration is zero, negative,
nonfinite or produces overflowed throughput. Unusable throughput is `null` with
a reason. These examples do not authenticate a model call or its token count.

## API and limits

`run_document_batch(plan, expected_plan_fingerprint=..., output_root=...)` runs
only a caller-authorised synthetic plan. Hold the expected fingerprint separately.
The root must already be private and the run identity must be unused. The plan
admits at most 16 attempts, 64 bound files, 8 GiB of total bound file bytes and
262,144 canonical JSON bytes. Each direct-child timeout is at most 120 seconds;
each retained stream budget is at most 1 MiB. The plan and start record are
persisted before invocation; bound artifacts are rehashed before every attempt.

`inspect_document_run(directory, expected_plan_fingerprint=...)` accounts for
every planned attempt without running a process. An intact start with no result
is `outcome_unknown`; an absent start is `not_attempted`; a contradictory or
malformed record is `invalid_record`. Partial runs are never automatically
resumed, overwritten or retried. Record a separately justified new run identity
when another execution is needed and retain the earlier attempt in the analysis.

These guarantees apply to one evidence root/run identity. The owner can still
change files and recompute fingerprints. The runner does not authenticate loaded
code/model identity, guarantee global exactly-once execution, isolate networking,
contain descendants or impose a hard memory limit. Artifact hashing falls outside
the child timeout and warms file caches. Raw argv, environment and streams require
review before publication. This archived exercise contains invented text only.

The 70 focused tests exercise real child outcomes and discriminating malformed
receipt, interrupted-run, duplicate-claim, overlarge-plan and numeric edge cases.
The POSIX runner rejects unsupported platforms; pure timing observations remain
cross-platform. No core dependencies, native-study policy or CI gates changed.

## Reproduction

Use the locked repository environment and an unused path with an existing parent:

```sh
uv run --no-sync python evaluation/results/document-run-20261213/exercise.py \
  --output-root /tmp/rcagent-document-exercise-new
uv run --no-sync pytest -q tests/test_document_run.py
```

The exercise constructs a fresh plan using the current interpreter and writes a
new private evidence root. Archived absolute runtime paths identify the actual
historical execution and should not be reused as portable commands. A checkout
also does not preserve private directory modes, so inspect the original private
run or create a new exercise instead of weakening the ownership checks.
