# Blood-gas hosted validation and receiving record

## Scope and continuation

On 2 December 2026 (Australia/Brisbane), the user instructed this existing
blood-gas lane to proceed with the remaining work. The bounded implementation
and the [original local receipt](./blood-gas-20261202.md) were preserved.
Current `master` at `341b35780e42bfa109346b0164b3c643bc86b42b` was merged into
the local branch without changing the reviewed adapter or its fixtures/tests.
The existing validation route is [draft PR #233](https://github.com/edithatogo/rcagent/pull/233).
The user remains the sole integration/merge owner. No protected-branch merge,
release, private data, clinical use or complete D3 admission is authorised by
this engineering receipt.

## Source identity and reproducibility

The Git CLI had no push credential. The connected GitHub service recreated the
commits without obtaining or changing credentials. Commit metadata differs;
the tree SHA was compared and matched at every stage, preserving ADR-first
ordering. The local original patch and branch remain available.

| Stage | Local commit | Remote commit | Identical tree |
| --- | --- | --- | --- |
| ADR | `725c7dde49bac0a93172aca2dd5c0a2a8b96b650` | `5d86f8428fa97a9bfd237798f3c81d1e9ce34216` | `87dd1ee510cc8110b08e455b560062be66046452` |
| Implementation | `d5c8cb1e3630f71dc7d7cee151607bf1eb62bb48` | `38723152b1c945429aa2dd7b881da3c42cbf3ce1` | `4da0bdb4dbbaae89983a8882a4f85fc227efed0c` |
| Original local evidence | `71a2e3aaf6c8c3d68ab16d4e8edad52059b06a9b` | `31365fb8ad436f50f43f520e629cdfbb7a6c4ab9` | `29459e2840ea91c12157d36828676a44d8a6f7a6` |
| Current-master reconciliation | `6993f1a9fd3610ab2646a6fabc63e094af3b8472` | `5b0b1b71613520f04f1659c995b38db981ae1b80` | `4cdee7d22bcea92f81261905af94cf4d8113e386` |
| Windows fixture repair | `20b7f3fba8194461d804189ca65c07790e4145d0` | `8914cda4c9cd15f9bf887ea8352b931e6a57b4ce` | `49b949cbb90647a6ddb6bb1332f0dc3031f971bd` |

After reconciliation, the local adapter and gate-regression selection passed
**223 tests**. Ruff, formatting (226 files), ty, strict basedpyright (zero
diagnostics), baseline comparison against the full current-master SHA, Bandit,
Vulture, repository governance and `git diff --check` passed. The first baseline
invocation rejected a named ref as required; the corrected full-SHA invocation
passed without a source change. Existing Bandit source-comment warnings remain
disclosed; this is not a warning-free result.

The hosted source head is `5b0b1b71613520f04f1659c995b38db981ae1b80`. GitHub's
actual PR checkout is `85ae4321d2134fafc4cd982b903279e247c37a5a`, whose parents
are that head and `341b35780e42bfa109346b0164b3c643bc86b42b`. Its tree is also
`4cdee7d22bcea92f81261905af94cf4d8113e386`. This binds the hosted checkout to the
reviewed and locally rechecked source rather than merely to a branch name.

## Initial hosted validation and Windows fixture repair

[Quality run 46760936359](https://github.com/edithatogo/rcagent/actions/runs/46760936359),
attempt 1, completed with **failure** at 2 December 08:39:30 AEST.

| Platform | Passed | Failed | Skipped | Overall coverage with branches enabled | Job |
| --- | ---: | ---: | ---: | --- | ---: |
| Linux / Python 3.15.2 | 4,252 | 0 | 1 | 94.97% | 143049022852 |
| Linux / Python 3.11.18 | 4,252 | 0 | 1 | 94.97% | 143049022742 |
| macOS / Python 3.15.2 | 4,252 | 0 | 1 | 94.99% | 143049022701 |
| Windows / Python 3.15.2 | 3,990 | 1 | 262 | 90% rounded display; existing floor deferral | 143049022772 |

All four checkout logs identify the merge commit above. Linux's existing
socket/session tests ran successfully on the supported runner. This resolves
the earlier local execution restriction for that observed source/environment;
it does not make the failed complete matrix a pass.

Mutation job 143049022970 passed all 15 unmodified boundary tests and killed
**24/24 mutants** without excluded verdicts. Profile job 143049022204 passed
all **300 synthetic round trips**, and Vale job 143049022694 passed. The
combined coverage job 143052745495 was skipped because Windows failed; the
required aggregate job 143052743919 failed. Six of nine jobs succeeded, two
failed and one was skipped. No combined coverage success is claimed here.

The Windows failure was confined to the controlled-process fixture in
`tests/test_blood_gas_imaging.py`. Text-mode writing translated its LF input
to CRLF, while the assertion expected the original LF bytes. The production
extractor correctly hashed the bytes it received. Independently recomputing
both forms reproduced the exact hosted pair:

- LF: `8d03a86a880527ffa0c7cd4beb4130b4ec97ef0206e2dee673787fefbaf0c89b`.
- CRLF: `6e15a7b784666a587f72f78c323ebc880d3b8487da81e1e871c12519d44756d8`.

The fixture now writes explicit UTF-8 bytes and tests both LF and CRLF success
cases, retaining the existing missing-output, old-engine and destination-race
failures. This adds one test. The adapter and gate-regression selection passed
**224 tests** after repair; focused lint, format, ty and whole-project strict
basedpyright passed. Production code, hash semantics, retained-byte assertions,
workflow files, coverage thresholds and typing baselines are unchanged.
An independent engineering agent inspected the one-file diff and ran only the
five parametrised process-contract cases: **5 passed**, with no required
findings. The inspected file SHA-256 was
`a33295c0352fe054380bb6a692a9664c4135521a0cce567a52b47c2db9670b4a`.

The next normal hosted run must validate the corrected head. This record
preserves the failed first run; final-head results are linked in PR #233's
receiving section rather than retroactively assigned to this earlier head.
The [machine-readable observation](./blood-gas-hosted-20261202.json) records
the initial run and repair. The PR's current receiving record is the authority
for later head/run identities and results. This documentation-only receiving
update makes no unobserved final-head success claim.

Dependency Review (46760936402), Privacy and secrets (46760936605), Synthetic
input properties (46760936492), OpenGrep SAST pilot (46760937734), Mermaid
diagram extensions (46760936397) and Agent Skill Conformance (46760936418)
all passed on the initial head. OpenGrep retains its existing tools-only scope.
The separate Offline AI security run 46760937728 was queued with job
143049027901 requesting `self-hosted`, `linux`, `x64`, `ai-security-offline`;
the observed runner ID was zero and runner name empty. It is not a pass.

The earlier local full-gate result remains **4,020 passed / 53 failed /
11 skipped**, with 94.05% branch coverage. One historical-object prerequisite
was repaired and its focused test passed separately. The 52 existing
socket-dependent failures were not skipped, mocked or bypassed locally; this
continuation uses the existing supported hosted runners. Later successful
execution is separate evidence and does not rewrite that historical result.

Actual Tesseract extraction remains supported by the original local synthetic
execution receipt. An optional hosted OCR skip must not be described as actual
hosted OCR execution. All confidence, source-retention and numeric-withholding
limits remain unchanged.

## Receiving overlaps with sibling adapters

A read-only agent comparison inspected CTG [PR #230](https://github.com/edithatogo/rcagent/pull/230)
at `b363906d6f669fc09d63db1df90fb07f8fa4dcf4` and spirometry
[PR #231](https://github.com/edithatogo/rcagent/pull/231) at
`3c9eb72b88d0580359fec3bf51e0101330918d29`. Their implementation and fixture
paths are separate. No edits were made to either lane, and no textual merge
conflict is claimed without an actual three-way merge.

Eight integration files overlap: `pyproject.toml`, `uv.lock`,
`tools/full_validation.py`, `tools/quality_gate.py`, `tools/coverage_inputs.py`,
and the corresponding three gate test files. The receiving integrator must
preserve all three extras and test dependencies and regenerate the combined
lock. All three use `packages = ["tools", "adapters"]`, leave base dependencies
empty and pin Pillow 13.0.0; spirometry additionally needs pypdfium2 5.13.0.

The command assertions currently represent different quality scopes: this lane
uses the complete `adapters` directory; CTG and spirometry name their own
directories. Receiving checks must cover every included production adapter and
retain zero typing debt, security checks and the 90% coverage floor. Choosing
one lane's command/assertion block unchanged is insufficient for the combined
test expectations.

Coverage admission also needs an explicit combined policy. This lane admits
existing Python files below `adapters`; CTG admits only the exact
`adapters/ctg_evidence` parent; spirometry admits its subtree. CTG has negative
tests for unrelated, similarly named and nested adapter paths. The receiving
change must reconcile measurement scopes and admission together, retain each
intended exclusion, and preserve all four nonempty branch databases, path
safety, source existence and the combined floor. This is receiving work, not
permission for a blood-gas lane to change another adapter's contract.

The Frontier Assurance index has separate blood-gas and CTG additions; preserve
both. Other Track 12 and modality ownership remains unchanged.

## Acceptance boundary

This receipt is a generated-synthetic software result. It does not close
Track 13, Checkpoint B, broad vendor-layout/firmware qualification, real-data
access, clinical validation, recipient entitlement or operational deployment.
Normal review and receiving checks remain with the existing integrator. Any
unavailable separate runner is an external dependency, never a passed check.
