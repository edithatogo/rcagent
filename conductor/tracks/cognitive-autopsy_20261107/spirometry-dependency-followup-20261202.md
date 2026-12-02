# Spirometry dependency and review follow-up — 2 December 2026

## Scope and receiving state

The owner requested that the remaining dependencies be addressed. The review
branch was at `5740ca2002dda089e984a2fe1997899ef370ab9a`; master had advanced to
`e7457040a0ad3bc63e7ee6fd16c07ceb856ad024`, leaving six integration conflicts.
Two further P2 review findings arrived after the previous handoff. This
follow-up corrects both in adapter `0.1.2` and reconciles the review branch.

The previous [delivery receipt](./spirometry-evidence-20261202.md) and JSON
retain their original source identities and results. The accompanying
[follow-up JSON](./spirometry-dependency-followup-20261202.json) freezes the
new 21-file source/test manifest and records local validation. The current
head and hosted checks on [PR 231](https://github.com/edithatogo/rcagent/pull/231)
remain the receiving authority. Earlier hosted success is not attributed to
this changed source. Master integration remains with the owner.

## Printed rounding intervals

[Review finding 4762462999](https://github.com/edithatogo/rcagent/pull/231#discussion_r4762462999)
identified a fixed-centre consistency check. On the previous source,
`FEV1 3.5 L`, `FVC 4.0 L` and `FEV1/FVC 90 %` were rejected although their
rounding intervals overlap. Conversely, precise values `3.500 L`, `4.000 L`
and `89.00 %` were incorrectly accepted by the fixed `0.02` allowance.

The parser now checks whether the FEV1 and FVC intervals admit the required
ordering and whether their attainable quotient overlaps the printed ratio
interval. It retains the existing positive-volume/15 L and ratio/1 physical
bounds. Directed one-ULP outward rounding covers floating-point endpoint
arithmetic; no replacement clinical-sized tolerance is added. Raw tokens,
normalised values, units, source regions and serialization fields are unchanged.

The 20 new cases include compact rows, mixed units, coarse and precise values,
touching endpoints, millilitre normalisation, contradictions and physical
bounds. They produced 11 failures and 9 passes before the production change,
then all passed. An independent agent reviewed the arithmetic and boundaries.

## Session-grade integrity

[Review finding 4762463008](https://github.com/edithatogo/rcagent/pull/231#discussion_r4762463008)
identified a typed-component recombination defect. The previous constructor
accepted B-grade summaries while retained manoeuvre quality was unknown.
The pattern assessment could then become `within_supplied_reference_range`.

An actual generated-synthetic PDF reproduced the complete serialization path:
one retained unknown attempt, a declared complete inventory, and a supplied
two-acceptable-measurement B summary were accepted by the old source. The
original `not_assessed` result became a serialized reference-qualified pattern.

`SessionQuality` now checks acceptable and usable counts against retained
assessments, separately for FEV1 and FVC. Definitive grades require known
quality for every retained attempt of the corresponding metric. Missing effort
evidence remains unknown. Existing metric-specific rules and grading thresholds
are unchanged. Forty-one unit cases and one PDF receipt regression cover count
over/understatement, incomplete inventories, hidden unknown attempts, U/F
substitution and valid FEV1/FVC differences. The frozen regression failed before
the fix and passes afterward. Independent agent execution reproduced the old
PDF exploit and confirmed rejection of the current construction.

## Branch and validation integration

The six conflict resolutions preserve both parent branches' work:

- Both `obs-chart` and `spirometry` optional extras and their test dependencies
  remain, together with the inherited `tzdata` requirement. Base dependencies
  remain empty. The merged lock passes `uv lock --check`.
- Coverage, Ruff, formatting, ty, strict basedpyright, Bandit and Vulture include
  both adapters. The four-database union gate, 90% floor, zero typing allowance
  and all existing security exceptions remain unchanged.
- The cognitive-autopsy index retains both modality records. Source fixtures,
  research receipts and the native OCR workflow added on master are preserved.
- The gate regression tests now require both adapter scopes. The portable
  `skills/rca-investigation` subtree is unchanged.

Independent review compared the conflict resolutions with both Git parents.
It found a stale Bandit scope assertion and an incomplete scope assertion in
the full-validation test; both were corrected. No dependency or artifact hash
from either parent was removed. The combined scope tests pass.

## Local validation

The restored environment uses Python 3.15.2 and uv 0.13.9 with the committed
lock. The hosted workflow retains its own pinned uv version.

| Validation | Actual result |
|---|---|
| All eight spirometry test modules | 349 passed, zero skips, 8.22 seconds |
| Combined validation/coverage/security/OCR gate contract tests | 98 passed, 1.57 seconds |
| `uv run python -m tools.validate_repository` | Passed |
| Ruff, formatting, ty, basedpyright and zero-debt checks | Passed; strict typing has zero errors, warnings or notes |
| Bandit, Vulture, repository checks and deterministic benchmarks | Passed; all seven benchmark cases passed |
| `uv lock --check` and staged whitespace check against receiving master | Passed |

The unscoped staged whitespace check against the older review head reports
existing whitespace inside two PDFs inherited from master. Both PDF blobs
remain byte-identical to `e7457040`; their recorded research bytes were preserved.
`git diff --cached --check e7457040` passes for this increment.

The eight-module run includes actual Tesseract extraction on invented input.
The deterministic pre-pytest commands from `tools.full_validation.CHECKS` were
executed in order and all returned zero. This is not a local full-suite pass:
Unix-socket creation is still denied with `PermissionError: [Errno 1]` in this
execution environment. The previously reconciled socket failures were not
rerun simply to reproduce the same environment limitation. Full, unchanged
socket-capable validation is required on the new published head's hosted jobs.

Agent reviews cover implementation, numerical boundaries, schema integrity
and integration scopes. They are not independent human review or clinical,
model, device or empirical qualification.

## First hosted integration result

[Quality run 46824223260](https://github.com/edithatogo/rcagent/actions/runs/46824223260)
tested head `1234f6cec21853ddb90c063634f126754538aff4` and tree
`7bd9a4411e462fddd5777fa89f292542f2806192`. It completed with failure. The
generated merge checkout had the same tree as the published head.

| Job | Actual result | Branch coverage |
|---|---|---|
| Linux / Python 3.15.2 | 4,961 passed; zero skips | 95.04% |
| Linux / Python 3.11 | 4,961 passed; zero skips | 95.04% |
| macOS | 4,943 passed; 17 skipped; one failed | 94.45% |
| Windows | 4,682 passed; 278 skipped; one failed | 90% displayed; existing union deferral |
| Required four-platform union | Skipped after platform failure | No accepted union result |
| Aggregate acceptance | Failed | Not accepted |

Both platform failures were the final encoded-PNG equality assertion in
`test_optional_native_producer_when_runtime_is_present`. Its preceding exact
text check passed. Installing the shared PDF runtime made this inherited
optional producer test run on all four platforms. This result establishes
different PNG files; it does not establish whether decoded pixels differ.
The adapter tests did not produce these failures.

Patch coverage passed at 92.41%. All 24 release-boundary mutants were killed,
the 300-iteration synthetic profile passed, and prose lint passed. These
successful jobs do not replace the failed matrix and skipped union.

The frozen native-document recipe identifies its PNGs as fixed input views,
not independent rendering gold. The historical experiment records one Linux
runtime's byte equality. The evaluator separately binds each observation to
the original PNG bytes supplied for that run. A local counterexample changes
only lossless encoding and PNG text metadata: both files differ while their
RGB modes, 512 by 384 dimensions and all decoded pixels remain identical.

The first comparison repair checks exact decoded pixels, verified PNG format, mode,
dimensions and page inventory, while retaining original-byte observation and
grounding hashes. Three new controls accept a different lossless encoding with
matching current-byte hashes, reject stale hashes for identical pixels, and
reject a one-pixel change. Mismatch diagnostics contain hashes and a difference
bounding box rather than PNG payloads. The 44-case native-document suite passes
locally with zero skips, including the actual renderer. Ruff, formatting, ty and
strict basedpyright pass with no typing diagnostics.

No frozen research file, production evaluator, dependency, platform exception,
skip condition or tolerance changed. That candidate's test hash and local
results are retained in the follow-up JSON at revision `dd432d5a`; the spirometry
manifest is unchanged. Its subsequent platform result is recorded below.

## Observed cross-platform raster differences

[Quality run 46827676345](https://github.com/edithatogo/rcagent/actions/runs/46827676345)
tested head `dd432d5a3bb886b60d511a8163216b1cda9b3efb`, tree
`5297459e0507f65ac2473f531aa0b671b872fbb0`, and completed with failure at
06:57:10 UTC on 2 December 2026. Generated merge `81b64f82272d22d346f63f9e8337488c6ee6b893`
had the same tree as the published head.

| Job | Actual result | Branch coverage |
|---|---|---|
| Linux / Python 3.15.2 | 4,964 passed; zero skips | 95.04% |
| Linux / Python 3.11 | 4,964 passed; zero skips | 95.04% |
| macOS | 4,946 passed; 17 skipped; one failed | 94.45% |
| Windows | 4,685 passed; 278 skipped; one failed | 90% displayed; existing union deferral |
| Required four-platform union | Skipped after platform failure | No accepted union result |
| Aggregate acceptance | Failed | Not accepted |

Both failing jobs passed text equivalence and original-byte hash checks before
the exact decoded-pixel comparison failed. The page-one differences occupied
bounding box `(40, 46, 248, 150)` on both platforms. The decoded-pixel SHA-256
values were:

| Witness | SHA-256 |
|---|---|
| Archived expected raster | `822eff9efcdfb94646c8a330752fe71e520cc9297fab88aa6e2c5b4aad57a9de` |
| Windows current raster | `eeb06efa281f78dc1841df22dd7be92cc6b8cf4596978732ecbf805c8ad3cb6e` |
| macOS current raster | `cfe3ee5057d29e8f07ff1ad12562456f8919efad714f09bb3d226b3f8e1c61d3` |

These observations disprove an encoding-only explanation and establish actual
cross-platform raster differences. The cause within the rendering stack was
not isolated. The archived Linux result remains intact; it does not establish
identical output from other platform runtimes.

Patch coverage again passed at 92.41%, all 24 mutants were killed, the
300-iteration profile passed, and prose lint passed. Only the two successful
Linux coverage inputs were retained. No four-platform union measurement or
artifact exists for this failed run.

## Current-runtime rendering contract

The frozen recipe expressly excludes independent rendering-gold status for
the archived PNGs. Independent agent review supports testing the adapter's
pixel transfer and rendering configuration against a separate current-runtime
PDFium call using that recipe. The reference path must open the hash-verified
frozen source independently and must not obtain pixels, page choices or settings
from adapter observations or production extraction helpers.

Exact page inventory, PNG format, mode, dimensions and every decoded pixel
remain checked. The reference call uses scale 2, zero rotation and crop, and
disables forms and annotations. Observation and grounding hashes remain bound
to the original adapter-emitted PNG bytes. A hash-consistent one-pixel change
must still fail the separately rendered comparison.

This tests adapter transfer and configuration within each installed runtime.
Both paths use the same native library, so shared PDFium defects remain outside
its detection scope. It does not authenticate rendering generally, alter the
production evaluator's qualification flags, or qualify a new study or device.
The implemented test has 44 cases, all passing locally with zero skips in
0.46 seconds. It retains the previous three controls and adds the actual
producer's hash-consistent pixel mutation inside its existing runtime test.
The evaluator accepts that record's byte bindings, but the separate render
comparison rejects the changed pixel with bounding box `(0, 0, 1, 1)`.

A bounded in-memory fault probe changed only the production render calls to
180-degree rotation. Dimensions, text and byte bindings still passed; the
unmodified reference-render path rejected the changed pixels with bounding box
`(40, 46, 472, 338)`. This demonstrates configuration discrimination beyond
matching dimensions or internally consistent hashes. The fault was not written
to production source. Ruff, formatting, ty and strict basedpyright passed with
zero typing diagnostics. The test hash and independent review are recorded in
the follow-up JSON. Current-head hosted acceptance remains separately required.

## Full-gate typing declaration follow-up

[Quality run 46830017702](https://github.com/edithatogo/rcagent/actions/runs/46830017702)
tested head `875ec0e170dc5685710f85a3d43ae5b44e266cb5`, tree
`dc843bf4f645ef3854bbfc103a1de5d2e5d75557`. The generated merge
`e2246814723698fca07d38411225497b096a5924` had the identical tree. All four
platform jobs stopped before pytest: Vulture identified the type-only
`DirectPage.render` parameters `may_draw_forms` and `draw_annots` as unused
variables at 100% confidence. The focused lint/type checks had not included
this dead-code gate. No matrix test counts, raster verdicts, coverage inputs or
union result were produced. The union was skipped and aggregate acceptance
failed; the run completed at 07:08:35 UTC on 2 December 2026.

Ruff, formatting, ty, basedpyright, the typing baseline and security gates passed
before Vulture stopped each platform. The separate mutation job killed all 24
mutants, the 300-iteration profile passed, and prose lint passed. Those results
do not validate the still-unexecuted platform tests.

The bounded correction expresses the same required render keyword names and
types with `TypedDict` and `Unpack`. It changes the protocol declaration only;
the direct render invocation, exact comparison, pixel/hash controls, frozen
artifacts and production code remain unchanged. No dead-code suppression,
allowlist, allowance, threshold or skip is added. All eleven commands in
`tools.full_validation.CHECKS[:-1]` then passed in repository order, including
Vulture with an empty log and all seven regression benchmark cases. The focused
native suite passed all 44 cases with zero skips in 0.50 seconds. The follow-up
JSON retains every command's exit and log hash. Independent review confirmed by
AST comparison that every runtime function, render invocation, comparison and
hash control was unchanged. The final test-file hash is
`bbb6cb9f5db98feed7a4c024fdcf69b9941c877164bd326dd89e848a1c23e7ba`.
This is complete local pre-pytest validation plus focused tests; the full hosted
matrix and its four-input coverage union still require current-head execution.

## Offline-security dependency and wake condition

The existing owner is
[repository-standards #180](https://github.com/edithatogo/repository-standards/issues/180).
PR 231's previous [run 46765805049](https://github.com/edithatogo/rcagent/actions/runs/46765805049)
was still queued with no assigned runner when this follow-up began.
The caller's pinned workflow at
`36362fa872e4ce747266a6e795fcefa3dd343f67` resolves correctly; no caller defect
was found. `enforce_ai: false` does not change its runner selection or preflight.

The [central workflow snapshot](https://github.com/edithatogo/repository-standards/blob/c1dbed53db94e0aaa8df1cdce7de886aa878b79c/.github/workflows/reusable-ai-sec-pipeline.yml)
still defaults to the same self-hosted labels. Its hosted qualification
exception is restricted to `aegisworkbench` with `enforce_ai: true`; it does
not provide an rcagent route. The
[existing owner checkpoint](https://github.com/edithatogo/repository-standards/issues/180#issuecomment-7282225721)
also retains image vulnerability/release and actual runner/application
qualification as incomplete. A source repin alone cannot establish those facts.

The next infrastructure action is for that workstream to establish an approved
Linux x64 runner eligible specifically for rcagent, with all four labels
`self-hosted`, `linux`, `x64`, `ai-security-offline`, Docker, a qualified
`SECURITY_IMAGE_DIGEST`, and the matching local image. The host must satisfy
the existing isolation and release requirements. No runner host was reachable
through the available remote-terminal connection in this session; host access
was requested while the bounded code fixes continued.

Resume consumer acceptance when the operator supplies the qualified image and
runner identity and the current-head queued job executes. Retain its actual
conclusion and artifacts; do not count queued, cancelled or bypassed execution
as success. The prior branch-protection read returned HTTP 403, so this
receipt makes no claim about the check's merge-requiredness. No runner,
credential, workflow route, threshold or security gate was changed to evade
this dependency, and no parallel central remediation project was opened.
