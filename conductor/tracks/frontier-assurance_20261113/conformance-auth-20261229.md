# Track 13: authenticated conformance transport maintenance

Date: 29 December 2026 (Australia/Brisbane).
Owner: [Track 13 / #125](https://github.com/edithatogo/rcagent/issues/125).
Implementation base: `28a710b21b0e7782e4d9eec4018178c931ff5ef0`.

## Problem and existing ownership

The receiving observation for [conformance run 52438019103](https://github.com/edithatogo/rcagent/actions/runs/52438019103),
job `162213814222`, artifact `18109786916`, records the pinned official validator
and complete project profile passing while the live drift request returned
HTTP 403 with a rate-limit message. `upstream_drift.status` is
`upstream_unavailable` and `current_conformance` remains false.

The same class of failure is preserved in Track 18's
[2 December attempt](../investigation-representations_20261130/skill-audit-hosted-attempt-20261202.json).
[Issue #139](https://github.com/edithatogo/rcagent/issues/139) also records an
earlier unchanged-source bounded retry that passed. These historical results
do not establish a current pass or a current rate-limit reset time.

The existing helper sends unauthenticated requests despite an available
built-in workflow token. This is a narrow transport-maintenance leaf. Track 00's
archived conformance contract remains authoritative; Track 13 owns current
assurance maintenance. It is separate from IR05/A2, whose five reviewed files
remain unchanged. The live open-PR check before editing returned no incumbent
conformance repair. Root owns shared navigation, integration and publication.

## Exact owned files

- `tools/check_skill_drift.py`
- `tests/test_check_skill_drift.py`
- `.github/workflows/skill-conformance.yml`
- `docs/skill-conformance.md`
- `conductor/tracks/frontier-assurance_20261113/conformance-auth-20261229.md`

No other source, gate, baseline, dependency, permission, threshold, workflow
trigger, retry policy or shared Conductor file is changed by this leaf.

## Transport contract

The workflow passes `${{ github.token }}` as `GITHUB_TOKEN` only to the existing
conformance validation step. `permissions: contents: read` remains unchanged.
The install, artifact-upload and test steps receive no new token environment.
No personal credential or new repository secret is introduced.

The existing helper reads `GITHUB_TOKEN` only for an original Request whose
scheme is exactly `https` and authority exactly `api.github.com`. Both existing
fixed upstream API URLs meet this condition. A missing or empty token retains
the existing unauthenticated request. A supplied token with whitespace,
control or non-ASCII characters fails with a generic message before it becomes
an HTTP header, so malformed header diagnostics do not repeat its value.

The token is placed in an `Authorization` header using standard-library
`Request.add_unredirected_header`, rather than a normal header. Python's
[Request documentation](https://docs.python.org/3/library/urllib.request.html#urllib.request.Request.add_unredirected_header),
checked on 29 December 2026, specifies that this header is not carried to a
redirected request. Synthetic checks exercise the standard redirect handler
without following a network URL. The token is never added to a URL, source
baseline, receipt, diagnostic or command line.

This uses GitHub's documented
[built-in workflow token route](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token)
and [REST authorization header](https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api).
It changes how the existing requests authenticate, not which source is trusted
or what constitutes current conformance.

No new retry, token refresh, source substitution, authenticated-failure fallback,
connector fallback or offline promotion is added. Existing standard-library
redirect handling remains, with the authorization header omitted. A failed fetch still returns
`upstream_unavailable`; offline mode remains `offline_not_current`; normative
changes still require review. The pinned validator revision
`69ef37e9424c0a7ea9dd2293b559e43ec8176379` and complete-profile/current-conformance
requirements remain unchanged. Token presence does not establish success.

## Bounded verification and acceptance

Tests use only original synthetic tokens and injected local responses. Ambient
`GITHUB_TOKEN` is cleared in this test module. Cases cover token-present and
token-absent requests, both fixed API calls, exact scheme/authority scope,
credential omission on redirects, generic malformed-token failure and unchanged
HTTP 403/unavailable, offline and normative-drift behavior. Existing runner
contract tests remain part of the focused regression run.

No live upstream endpoint, new installation, workflow dispatch or retry is run
by this implementation agent. Focused test/static results and exact source/log
hashes will be retained separately. Only an actual hosted receiving result can
establish restored current conformance. The original failed receipt remains
valid historical evidence even if a successor passes.

## Observed local execution

The existing locked Python 3.12.16 environment was reused. An import check
resolved `tools.check_skill_drift` to this isolated worktree. No installation or
dependency change was made.

| Check | Observed result |
| --- | --- |
| New request-contract cases plus existing runner tests before the transport edit | 10 failed, 58 passed in 0.37 seconds. Failures demonstrated the missing token/header handling and pre-transport token validation. Raw output retained. |
| The same focused modules after the transport edit | 68 passed in 0.26 seconds. |
| Ruff check | Passed for the modified helper and test module. |
| Ruff format check | Both modified Python files already formatted. |
| ty with the explicit locked interpreter | Passed. |
| Strict basedpyright with the explicit locked interpreter | 0 errors, 0 warnings, 0 notes. |

The command scope was `tests/test_check_skill_drift.py` and
`tests/test_run_skill_conformance.py`; all request paths in the cases above use
injected local responses. The coordinator handoff retains exact command lines,
stdout/stderr, source hashes and a freeze manifest, including the initial
failing run. No typing allowance, ignore or test exclusion was added.

Independent agent review and hosted receiving remain separate from these local
observations. No restored live-current-conformance claim is made by this leaf's
local execution record.
