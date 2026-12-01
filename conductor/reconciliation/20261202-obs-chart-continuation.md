# Observation-chart continuation: validation and receiving preparation

- Date: 2 December 2026 (Australia/Brisbane).
- Original reviewed local implementation: `206e912662e1c980dff61e01eda7501eebe3b52f`.
- Original ADR-first commit: `5ec422a74cd27ea8f091d2d1eece8d89f2650eca`.
- Receiving master inspected: `341b35780e42bfa109346b0164b3c643bc86b42b`.
- Isolated continuation branch: `feat/obs-chart-evidence-ci`.
- Local current-base merge: `0bbd9cfb29c00a5ed086f04a617704aecf8bcdb1`.

## Authority, scope and ownership

The owner instructed this existing observation-chart lane to proceed with its
remaining work. This authorises the bounded implementation repairs, local
current-base preparation, verification and draft-PR handoff. The owner retains
receiving integration and merge authority. Track 12/13/14 parent acceptance,
official clinical-form registration, real-case applicability and deployment are
unchanged. Inputs remain invented synthetic images and records.

The original branch and [first receiving record](./20261202-obs-chart.md) are
preserved. Current master merged cleanly into an isolated continuation worktree;
both independent Conductor index sections remain present. No accepted upstream
document/timeline implementation or receipt was rewritten.

## Concrete remaining defects and rework

### Mandatory native OCR evidence on Linux

The normal quality environment installed OpenCV/NumPy but did not require the
Tesseract executable or English traineddata. Fourteen vision cases and two CLI
cases could therefore skip on a nominally green platform job. The existing Linux
validation members now install `tesseract-ocr` and `tesseract-ocr-eng`, then run a
fatal, bounded capability preflight before the unchanged full gate.

Six workflow-contract cases check ordering/fatality and execute the actual
embedded preflight under ready, missing executable, missing English, command
failure and timeout conditions. The real local preflight also passed with
Tesseract 5.5.0 and `eng`. Other operating systems keep explicit optional-capability
semantics; a green job alone does not establish native OCR execution there.

The [Tesseract installation guidance](https://tesseract-ocr.github.io/tessdoc/Installation.html)
identifies the engine and language data separately. No third-party action,
new model service or change to the required platform/coverage gates is introduced.

### Python receipt admission and verification

Independent review reproduced an equality-overriding `ColumnAudit` subclass
which allowed a forged total of four to survive receipt verification for
preserved observations scoring zero. Equality-overriding strings also bypassed
the explicit profile and default-BP confirmation checks. These counterexamples
affected the public typed Python API; the normal generated PNG/JSON CLI pathway
did not create these objects.

The repair rejects overridable record/container/scalar types at authoritative
boundaries and checks re-derived receipt content without trusting user-provided
equality. Recursive revalidation also preserves fixed qualification/capability
fields, review requirements and unknown recording/availability clocks after
constructor bypass or field mutation. Concrete fixed-offset and `ZoneInfo`
datetimes remain supported. Scoring thresholds, time-origin conventions and
synthetic template geometry are unchanged.

Forty new regression cases preserve the reproduced failures and related boundary
cases. The focused model/audit/rule/timing run passed all 277 tests (237 existing
plus 40 new); scoped Ruff, formatting, ty and basedpyright passed with zero
diagnostics. A separate agent reviewer reproduced rejection of forged clinical
qualification flags and approved the stable four-file production diff. These
agent reviews share model family/context limitations and are not clinical
qualification.

### Portable DST regression

With `PYTHONTZPATH=''`, the existing Sydney DST-fold test failed because the locked
test environment had no fallback IANA database. This matters on Windows, where a
system database is not normally available. The test extra now includes pinned
`tzdata==2026.6`; the exact artifact was already present in the lock, so only the
two dependency edges changed. Base runtime dependencies remain empty and the
`obs-chart` runtime extra is unchanged.

After locked installation, the unchanged DST-fold test passed with an empty
system timezone path and the packaged database. It still checks a genuine
30-minute difference between the two Sydney fold instants. No timezone test was
skipped or replaced with a fixed-offset approximation.

## Verification and receiving state

Local continuation revalidation and the bounded agent review are complete.
Both requested commands were executed again against the updated current-base
checkout, using Python 3.15.2 and the locked test/validation/assurance/image extras.

| Check | Actual local result |
| --- | --- |
| `uv run python -m tools.validate_repository` | Passed |
| Ruff, format, ty, basedpyright and zero-debt ratchet | Passed |
| Bandit, Vulture, configuration and benchmark registry | Passed |
| Deterministic regression benchmarks | 7/7 passed |
| `uv run python -m tools.full_validation` | Exit 1: 4,475 collected, **4,412 passed, 52 failed, 11 skipped**, in 101.91 seconds |
| Seven observation adapter/CI test files | **358 passed**, including actual local image/OCR execution |
| Combined coverage with branch measurement | **94.26%**; 95.48% lines and 91.03% branches; unchanged 90% combined floor met |
| Failure-set comparison | Exact same 52 IDs as the retained pristine-base socket/process reproduction; no new failure IDs |

The full log is `obs-chart-continuation-full-validation.log`, SHA-256
`b1f7c7cc65d7e8636221c04809dc0844c18d0cedfa882c5e4681c9c7ddbd3a36`.
The earlier missing historical Git object is restored; its test passes in this
full invocation. The host still denies Unix-domain socket creation. No skip,
assertion, permission or quality gate was weakened. The earlier 53-failure full
run and 52-failure pristine-base reproduction remain historical evidence.

The final reviewed production identities are:

| File in `adapters/obs_chart_evidence/` | SHA-256 |
| --- | --- |
| `models.py` | `056b33225e3ecc67e6f5489b8dc96937b5a13ff1b3a287f9d18b4328bc30544c` |
| `audit.py` | `59cf38b04d263b315ef08731976bb8b0c31ba5c7747fee9769633724d38d21f2` |
| `rules.py` | `f2c28eb64993d47ee27571a46689acf4ebea96cd400a82f30efddbe3648d2eac` |
| `timing.py` | `745a3ab3baecc9148e74672c9764eb108b27e5fa2671c094b675e93211acb3d8` |

Both native CLI demonstrations were rerun with the repaired implementation. The
input PNG retains SHA-256
`631b192064f82357708e6bedb7aef4e9301bcb29cf5d6e2c7ca96c82693513a1`.
Accepted point counts remain 9/9/9/0. Q-ADDS still calculates four against written
two in c2; c4 still has nine source-linked illegible-plot gaps. SAGO remains
non-additive. Newly exported receipts carry the repaired implementation hashes;
the earlier receipt files remain preserved as historical outputs.

Hosted platform verification belongs to the draft PR at its published head and
is distinct from these local measurements. A draft PR is the handoff for the
owner's receiving decision; it is not authority for this lane to merge into
master. This local record does not declare hosted execution, a green full gate,
clinical qualification or a merge.
