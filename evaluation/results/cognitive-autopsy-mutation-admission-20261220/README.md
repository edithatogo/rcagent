# CAW11 mutation-candidate admission evidence

Base: protected PR #291 at `083a7b0e5df88a1dd81c5fecd00c245f72770f41`. Only new files are added; its source and synthetic condition fixture remain unchanged.

The new consumer retains every planned candidate as admitted, invalid, caller-rejected or unattempted. It delegates all six-cell source/clock/one-factor checks to the existing public preparer and preserves hash-bound parent/source lineage without raw source text or exception diagnostics. Cross-candidate source-version conflicts invalidate every owner.

## Observed software evidence

- Test-first commit: `097f1a386d1edca281e53973db3a43faf101f0a9`; missing-module red observation is retained.
- Exact production blob: `c768e16fd26e07455677593b1b8b385b03140b82`; tests: `c0cbc3707df2c588838f5ac5681d01d8b7b96bf9`.
- **32 tests passed in 2.49 seconds.** Combined line/branch coverage **98.9010989010989%** (119/120 statements; 61/62 branches).
- Scoped Ruff/format/ty/Bandit/Vulture passed. Correct basedpyright 1.40.2 entry point returned zero errors, warnings and information diagnostics in 2.189 seconds.
- The initial test-only ty failure and both red/green stages remain in `validation.json`; no historical result was rewritten.
- The five-candidate synthetic replay retained **1 admitted, 1 invalid, 1 caller-rejected, 2 unattempted** and **2 actual preparation calls**. This is an engineering example, not model-performance or patient evidence.

Run the local example from the repository root:

```sh
PYTHONPATH=. python evaluation/results/cognitive-autopsy-mutation-admission-20261220/replay.py
```

`observed.json` retains its frozen metadata plan and complete receipt. `coverage.json` is the actual final coverage report. Source/test SHA256 and inherited protected-file identities are bound in `validation.json`.

Three-role exact-source review is complete: acceptance by /root, evidence integrity by /root/support and safety/privacy by /root/scoring. The original attributed JSON blobs are copied unchanged; all report no unresolved finding. See [the panel](./agent-review-panel.json) for exact identities, limits and evidence. Full repository and current-head hosted receiving remain separate gates. All model, renderer and mutation-execution counts are zero. No clinical rubric, family independence, source-rights admission, actual isolated session or scientific/clinical qualification is inferred.
