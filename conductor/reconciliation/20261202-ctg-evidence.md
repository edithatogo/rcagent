# Synthetic CTG adapter engineering receipt

## Scope and authority

- Date: 2 December 2026 (Australia/Brisbane).
- Original base: `eec2e8c88e421b1845e16a10e9fc1b66c964a176` (`master`).
- Branch: `feat/ctg-evidence-adapter`.
- ADR-first commit: `05c18229c74af3d7bd38425d21dd5bf33698cb30`.
- Authority: the owner's explicit synthetic-only exploration and implementation request.
- Scientific owner: Track 12; engineering association: Track 13; potential consumer: Track 14.
- Data: generated analytic traces only; no patient CTG, dataset waveform or model-weight acquisition.
- Execution: local PNG decoding/digitisation; no adapter network, model invocation or deployment.

The [ADR](../../docs/adr/ctg-evidence-adapter.md) was committed before production
or fixture code. It records the bounded supported envelope and source evidence.
The [adapter usage guide](../../adapters/ctg_evidence/README.md) includes the
reproducible synthetic example and dependency/validation commands.

## Implemented increment

The optional Pillow profile provides deterministic dual-band pixel extraction,
explicit paper calibration/affine mapping, regular 4 Hz evidence arrays with
effective-resolution disclosure, per-channel loss/ambiguity, source/derived
digests, explicit clock offsets, negative receipts and original-coordinate PNG
overlays. Sticker transcriptions and retrospective panel statements remain
separate. The model protocol and immutable technical-input preparation exist;
all model outputs remain `not_run/no_qualified_backend` with null features.

Base dependencies stay empty. The wheel contains the adapter, and the existing
quality runner now includes it in lint, strict typing, security, dead-code and
coverage scopes. No typing allowance, baseline, required floor, CI workflow or
portable skill content is weakened or changed.

## Validation and panel status

Implementation and 55 focused synthetic tests pass. The full repository gate
is **not green in this environment**. Its lint, formatting, ty, strict
basedpyright (zero diagnostics), zero-debt baseline, Bandit, Vulture, mutation
configuration guard, repository validation and seven regression benchmarks
passed before pytest reported **3,937 passed, 53 failed, 11 skipped** across
4,001 collected tests. Total branch coverage was **93.84%**, above the unchanged
90% floor. All 55 CTG tests passed within that full run.

The failures are in existing prospective/session/Unix-socket tests and one
historical-source consistency test. This execution environment rejects creation
of Unix-domain sockets with `PermissionError: [Errno 1] Operation not permitted`.
Four representative failures were reproduced on an isolated, unchanged
`eec2e8c` worktree; the affected production/test files have no diff from that
base. The shallow clone lacked historical commit
`e6c1453d68b562829b99f40b925de6d287496601`; after fetching that exact public
commit, the historical-source test file passed **4/4**. The other 52 full-run
failures remain unresolved in this restricted environment. No skip, mock,
platform override, permission change or gate weakening was added to turn them
green. A full run on a permitted supported runner remains required.

Observed environment: Linux x86_64, CPython **3.15.2**, uv **0.13.9**,
Pillow **13.0.0**. Hosted CI pins uv 0.13.8; hosted/matrix results are not inferred.
Lock SHA-256: `13ce8a27c7e800758e4e7703c9b3042326d10b0e7ee2b4184dc8bb5eed594023`.

Commands actually run:

```sh
uv sync --locked --extra validate --extra test --extra lint --extra assurance --extra ctg-evidence
uv run python -m tools.validate_repository
uv run python -m tools.full_validation
uv run --no-sync python -m pytest tests/test_ctg_digitization.py tests/test_ctg_evidence.py -q
uv run --no-sync python -m pytest tests/test_prospective_study_inputs.py -q
```

A separate fresh environment passed `uv sync --locked --offline
--no-default-groups`, imported the adapter with **neither Pillow nor jsonschema
installed**, and passed adapter-only strict basedpyright using that environment's
interpreter with **0 errors, 0 warnings, 0 notes**. The normal development test
extra includes Pillow so ordinary CI exercises these fixtures. An offline wheel
inspection confirmed inclusion of the adapter; it was an intermediate build,
not a released artefact.

The initial full-gate attempt stopped at unused parameter names in the optional
Pillow Protocol declarations. The declarations/calls were changed to supported
positional signatures; Vulture then passed without exemptions. This failed
attempt remains a negative engineering observation.

The final frozen three-agent review and exact implementation revision will be
recorded in the receipt follow-up. Local source/testing does not establish a
green hosted gate, integration or release.

Initial agent reviews found and corrected separate time-origin semantics,
recomputed-hash domain-validation gaps, source/derived binding gaps and uncaught
PNG decoder resource exceptions. Regression tests retain these negative cases.
Agent agreement is engineering review only; exact reviewer model revisions are
not exposed and correlated model error remains possible.

## Remaining qualification and rollback

This is a bounded synthetic engineering increment. It does not qualify PDF
rasterisation, automatic calibration, arbitrary paper deformation, merged or
multiple fetal/maternal traces, model inference, clinical interpretation,
death-review findings or an operational pathway. D3–D8 and the parent tracks
remain open. Real-data use and model/data rights require their existing separate
authority and evidence; no permission is inferred from hashes or passing tests.

Rollback is the isolated adapter/tests, optional extra and its quality/packaging
scope additions. Preserve historical D0–D5 receipts and the portable skill core.
Public push, PR, hosted CI, merge and release are distinct from these local checks.
