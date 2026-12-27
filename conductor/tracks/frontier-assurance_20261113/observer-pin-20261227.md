# FA-MC01 · Verify the conflict observer revision

27 December 2026, 01:24 UTC · [Track 13](index.md) · [Issue 125](https://github.com/edithatogo/rcagent/issues/125)

## Scope

This follow-up to the [original adoption](merge-conflict-detector-adoption-20261202.md)
updates the source pair, denies cache access and tests that exact job shape.
The two executable files are `.github/workflows/merge-conflict-reconcile.yml`
and `tests/test_maintenance_workflows.py`. This record is separate from
the reviewed code. At review time #328 changed only the Mermaid workflow.
Keep its ownership and all scientific and quality gates unchanged.

| Input | Revision |
| --- | --- |
| Public master | `a14c0ea3b10d4c2152a9ace17b147b6e81e12100` |
| Reviewed code | `ffc0456bfe1289343d6133e70d25150a34f30631` |
| Reviewed tree | `1777f6e91fc5621aea24b6c104d59d37bf6c7064` |
| [Shared workflow](https://github.com/edithatogo/repository-standards/blob/f94e23c96bc1a5804a15a0c13d718cc304c72c40/.github/workflows/reusable-merge-conflict-reconcile.yml) | `f94e23c96bc1a5804a15a0c13d718cc304c72c40` |
| Shared workflow Git blob | `d63877df190fcf1fc0ab3e91d91c70144d552582` |
| Shared workflow SHA-256 | `742ec8df3eca6ccb9685eab3995240d61cd003f0597d277c05e56e9ebff90653` |
| Receiver workflow SHA-256 | `40e56f2172a5f120e65f72531232448438d91e10f37ce5d860a92327b4b876eb` |

## Local checks

Linux x86-64, CPU only. The first shared step was run from its pinned
definition in an empty directory with supplied job metadata. The older step
accepted an input differing from the loaded source. The new one accepted
the exact match and returned 2 for each of seven mismatches. These checks
exercise the shell condition. Actual hosted job metadata still needs verification.

The shared controller uses isolated Python 3.15.1. Its pinned checkout passed
92 tests across the automation, GitHub, controller and workflow modules.
The receiver's new cache assertion failed on the old job shape. After setting
`cache-mode: none`, these checks passed on CPython 3.11.18, 3.15.2 and
3.15.3 with 12 tests per interpreter, pytest 9.2.0 and PyYAML 6.0.4.
Test tools came from the package hashes in `uv.lock`.

```sh
python -m pytest -p no:cacheprovider -q tests/test_maintenance_workflows.py tests/test_quality_dependency_cache.py tests/test_full_validation.py
ruff check --no-cache tests/test_maintenance_workflows.py
ruff format --check --no-cache tests/test_maintenance_workflows.py
actionlint-kjanat .github/workflows/merge-conflict-reconcile.yml
```

Ruff 0.17.4 and actionlint.kjanat.dev 1.17.1 passed. The latter flagged
the prior implicit cache access. The local limit goes beyond the shared
renderer. Upstream actionlint 1.7.12 lacks this cache schema. The focused
test of the validation command does not exercise the full validation suite.

## Engineering review

Three read-only agents applied the [standing decision](../../decisions/20260830-001-legacy-agent-review.md)
to the code and tree above. Each was asked to review this proposal only,
without executing models or changing files. All relied on the same inputs,
so errors may be correlated. Exact reviewer model revisions were unavailable.

| Role | Finding and disposition |
| --- | --- |
| Acceptance | Keep completion events, read permissions, recursion guard and concurrency. The new cache assertion is a local requirement. All are preserved. |
| Evidence integrity | Limit claims to focused checks. The command, interpreters, source and test boundary are recorded above. |
| Safety and privacy | Check push effects separately from the observer. Require public identity and the existing disabled state of the self-hosted workflow before transfer. |

There was no unresolved disagreement over preparing this branch.
The reviewers abstained from hosted acceptance, integration, scientific,
clinical and release decisions. The offline AI workflow was manually disabled
at the public metadata check. If that state changes, hold transfer for a new
review. A `codex/**` push can run Agent Skill Conformance on standard Ubuntu.
The observer has a separate manual trigger. It reads public metadata, prepares
at most two proposals and cannot write a PR, branch or shared queue.

## Remaining evidence

The [base Quality run](https://github.com/edithatogo/rcagent/actions/runs/52022038997)
failed one frozen comparison on Python 3.11. Keep its inputs and requirements
unchanged. Require the full locked suite, applicable matrix, coverage and native
gates before acceptance. Check the actual receiving observer after integration.
Local outputs are retained with the rollout evidence. No application inputs,
model evaluation, external publication or operating authority are inferred.

To roll back, revert this follow-up as a unit, restoring the two previous
references and the prior caller test. Preserve the original adoption record.
