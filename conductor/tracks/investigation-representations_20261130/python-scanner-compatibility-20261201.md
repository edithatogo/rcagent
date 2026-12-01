# Python scanner compatibility repair — 1 December 2026

## Scope and disposition

This is the author receipt for a bounded receiving repair to eight synthetic
test files. It replaces 39 starred tuple annotations on stub positional
arguments with explicitly typed positional-only parameters. Production Python,
scanner source, engines, digests, rules, ignore controls, workflow scope and
quality gates are unchanged. This receipt is not independent approval or a
claim that all tests or security reviews passed.

The receiving source before this repair was remote commit
`539b1a2d34e8d15a0227e86b89b9bef2ec35e401`, tree
`33334b3c60ed73c97d1b95d2e5d10bcaf4856ba0` (local equivalent
`9f3091f754c203c83d6b7d62a6f383db82e026a2`). The final local scan additionally
includes the separately authored Mermaid repair
`658c984165c8152b218ef32b85cb42d934744c1b`. The receiving owner records the
composed commit, independent review and hosted results separately.

## Observed failure and rejected alternatives

The full-source Python profile in [run 46664783302, job 142703629019](https://github.com/edithatogo/rcagent/actions/runs/46664783302/job/142703629019)
failed its receipt check with `Supplemental scanner failed or reported a
different engine`. The portable profile and its nested Python supplement
succeeded in the same run. The wrapper's message alone did not identify a
version error.

A local reproduction used the unchanged public provider revision
`b224309002b8d6ff2e7c5818ac9ec93f9f3aaec4` and its checksum-pinned OpenGrep 2.0.0
Linux binary. A scratch-only observation wrapper retained the temporary JSON
and diagnostics before normal cleanup; provider files were not modified.
The engine reported version 2.0.0 correctly, returned exit 3, and produced eight
`PartialParsing` errors and eight skipped targets. All errors concerned the
eight test files below, at starred tuple annotations such as `*args: *HttpArgs`.
The original inventory contained 206 Python files; its Git paths, modes and
blob identities were identical to receiving master
`f9fd8e997d75fe2731326bee214fae402144de67`. This was an existing source/parser
compatibility problem exposed by the full-source scope.

A minimized starred-annotation example is valid under the local CPython
3.12.14 interpreter but fails both OpenGrep 2.0.0 and the provider-qualified
2.1.0 binary. OpenGrep 2.1.0 also reproduces all eight errors on the unchanged
206-file source inventory. Updating the engine therefore did not resolve the
observed problem. The [official 2.1.0 release](https://github.com/opengrep/opengrep/releases/tag/v2.1.0)
was inspected; no unsupported fixed-engine claim is made.

The alternative spelling `*args: Unpack[HttpArgs]` passes both parsers but
violates the repository's existing Ruff UP044 rule. Although Python documents
the [tuple-unpacking spellings](https://docs.python.org/3/library/typing.html#typing.Unpack),
that alternative was not applied to receiving source. Neither parsing errors
nor UP044 were suppressed.

## Implemented mapping and its limits

Each fixed tuple element becomes one positional-only parameter with its
existing type and order. Where an original body consumes its argument tuple,
an explicitly annotated tuple reconstructs the same values before that body.
There are 33 such forwarding tuples; six stubs do not use their positional
arguments and need no reconstruction. Existing keyword argument annotations,
defaults, decorators, return types, original bodies and assertions are retained.

| Original positional tuple | Ordered types | Stubs |
|---|---|---:|
| `PrimaryArgs` | `Path, str, str, str, Path, Path, Path` | 10 |
| `VerifyArgs` | `Path, str, str, str, Path, Path` | 10 |
| `HttpArgs` | `Path, str, str, bytes` | 8 |
| `ProcessArgs` | `list[str], dict[str, str]` | 3 |
| `tuple[list[str]]` | `list[str]` | 5 |
| `tuple[str, str, bytes]` | `str, str, bytes` | 2 |
| `tuple[Path, str]` | `Path, str` | 1 |

An AST comparison checked the bijection between each original tuple element,
new parameter and reconstructed tuple element. Original bodies compare equal
after removing only the inserted forwarding assignment. The retained 39-entry
mapping has SHA-256
`0d8481172fcaf8acb85dae029f727df9c98b977b1210514605f853e5e9692330`.
The independent reviewer separately inspected the same mapping and bodies.

This preserves the declared fixed tuple contracts and exercised call forms,
not every historically possible runtime invocation of a variadic Python
function. The explicit signatures reject extra positional arguments that the
old runtime signatures could accept despite their fixed tuple annotations.
The two `capture(path, *args, **kwargs)` stubs also now require `path` by
position. Their existing calls supply it that way. No public or production
callable is changed.

| Test file | Conversions | SHA-256 after formatting |
|---|---:|---|
| `tests/test_prospective_admission_adversarial.py` | 4 | `35dbcb8d9418de2a16abcb73f0c82403f850685c3fa5b1eccb47d9620e7bb773` |
| `tests/test_prospective_admission_coverage.py` | 2 | `7c054ca305b6b40c17205da815322bc2de26110afe61575ab42e1bafd34b0c77` |
| `tests/test_prospective_native_prerequisites.py` | 1 | `4e1c84624dced30a09ba513492164237008035ed0612c9dd33f4a8974e6fa78b` |
| `tests/test_prospective_primary_session.py` | 8 | `94c3c8beb05f1e94dfcfd8cc4f9488ee8747877a75010be3f81a4ea21afd4344` |
| `tests/test_prospective_server_session.py` | 11 | `458806c7d0f16e1e436b60d6a27c3d6f55c6d61a1f6408de6e3b760a29397ba5` |
| `tests/test_prospective_study_controller.py` | 8 | `8eb8817b1766a2d6fc3fc87d2f056fe7d7e2710e92a0cdde94cad2d29febe3eb` |
| `tests/test_server_process.py` | 2 | `a372044a41d9be975e75f9a840004ea32df1b8560148b8fcb6d21ad7e5001d47` |
| `tests/test_server_process_stop.py` | 3 | `c8f4248251e981070a8412e8f6a28e6cc6d07759aa0f04bcbfb174e523f954bb` |

## Validation

The locked repository environment used CPython 3.12.14 locally; this is not a
claim of executing the hosted Python version. Initial auto-detected typing
commands selected a different environment without required dependencies.
Repeating them with the existing repository virtual environment explicitly
selected resolved those environment diagnostics without source or gate changes.

| Check | Observed result |
|---|---|
| Ruff check on the eight files, including unchanged UP044 | Passed |
| Ruff formatting on the eight files | Applied and checked |
| `ty check --python <repository-venv-python> tools tests` | All checks passed |
| `basedpyright --pythonpath <repository-venv-python> --baselinemode=discard` | 0 errors, 0 warnings, 0 notes |
| Eight affected test files on original receiving source | 269 passed, 27 failed; 296 collected |
| Same eight files after repair | 269 passed, the same 27 test IDs failed; 296 collected |
| Existing retrieval, SVG-validator and distribution-source controls | 131 passed |
| Scoped whitespace/diff check | Passed |

The 27 failures exercise Unix sockets or worker sessions. A direct local
`socket.socket(AF_UNIX, SOCK_STREAM)` probe raises
`PermissionError: [Errno 1] Operation not permitted` before binding. The same
failure set on the unchanged source provides a local comparison, not a pass for
those tests. No tests were skipped, excluded or reclassified. The normal hosted
checks must establish the complete affected behavioural result on a runner
that permits these operations.

### Unchanged full-source scanner

The final run retained the provider's source inventory, profile selection,
strict parsing, rule IDs, `--no-git-ignore` and
`--x-ignore-semgrepignore-files` controls. The source inventory was captured
before and after the run and compared equal. Its entry point was repository
root `.`; no target was excluded to avoid a parse error.

| Applicable profile | Files scanned / admitted | Rule IDs | Errors | Skipped targets | Advisory matches |
|---|---:|---:|---:|---:|---:|
| Python | 206 / 206 | 68 | 0 | 0 | 136 |
| JavaScript / TypeScript | 79 / 79 | 114 | 0 | 0 | 38 |
| Total | 285 / 285 | 182 | 0 | 0 | 174 |

The profile wrapper returned exit 0. The six other bundled language profiles
had no applicable source targets. The complete bundle contains 393 rule IDs;
only 182 apply to these two source-language profiles. Four expected option
notices were retained and accepted by the unchanged provider receipt logic.
Advisory matches remain findings for source-bound review; this result establishes
parsing, engine and inventory coverage, not a clean security scan. Their
disposition is recorded by the receiving owner separately.

| Retained evidence identity | SHA-256 |
|---|---|
| OpenGrep 2.0.0 binary | `37e93f4da5fd04a18c5c1febbdd12f7e98dfccd4d0c9cf2593bcb25eeb462da0` |
| Provider-qualified OpenGrep 2.1.0 counterexample binary | `d6a68a84c01a3d8ee933f60847decf1b4d0fd7791a26833b32b95922baf28974` |
| Full rule manifest | `9a3be44a7c0f48e6220784fcc303bcbe54e4cfbd1e55f7826676f7689298993b` |
| Original receiving Python report with parse errors | `3b98612b104ee56961ed1f1234885057eb7d14fee3c8eeaa0be0448b643f2212` |
| Final source inventory | `37920b6131f758767fe0531ba3a413b7b4db9cd3ab80b105933c4c6325714152` |
| Final Python report | `7295f23f79e35f679275b7fd9dbd51ae7e9b709ff1958bfe521b6ccc05a74ad3` |
| Final JavaScript / TypeScript report | `f1da60d2e8c5a034e27a1cf4fcdeb5a8075f42cf7278448cd0e00732b8d8a1dc` |

Raw reports and reproduction metadata were retained in task scratch under
`opengrep-repro-20261201`; they are not published by this receipt. The committed
source, provider revision, binary checksums and unchanged scanner invocation
allow regeneration. This record does not attest to persistence of scratch
artifacts after the session.

## Review, remaining evidence and rollback

Author role: repository agent `/root/repo_timeline_audit`. The separate agent
`/root/local_timeline_methods` reviewed the mapping and current test-file bytes;
the receiving owner `/root` also inspected the transformation. Final dispositions
must bind to the committed repair and composed receiving source. These are
repository engineering agent reviews with correlated-model limitations, not
human clinical or organisational approval.

The receiving owner retains exact-head hosted Python, security and integration
checks. Unexecuted optional jobs are unavailable evidence, not passes. This
receipt grants no security exception or residual-risk acceptance.

Rollback is an isolated revert of the eight test-source edits and this receipt;
that restores the known parser failure. A future parser upgrade may remove the
compatibility need only after the same minimized example and complete source
inventory parse successfully while all current strict checks remain satisfied.
