# CTG reference compatibility continuation

- Scope: existing CTG lane and draft PR #230 only
- Authority: owner instruction to continue implementing and push the changes
- Prototype reference: `b363906d6f669fc09d63db1df90fb07f8fa4dcf4`
- Receiving master: `e7457040a0ad3bc63e7ee6fd16c07ceb856ad024`
- Local receiving merge: `c6b3482fafb3ad28f113544b102deaf6982b976c`
- Receiving tree: `9862dbfd46a1f8fb130b92a31fd6bca8baf9928b`
- Profile: `ctg-reference-compatibility-0.1-draft`
- Clinical interpretation: disabled; model inference and real-record use: not performed
- Release, clinical qualification and PR merge: not authorised by this continuation

## Preservation and recovery

The preceding local-only checkout and its commit objects were unavailable when
this continuation began. The previously reported commits
`94832663ee02d3cde26eb48e2f6ae894bd35ebee` and
`ccd31f4fd020b87a9ef4e037a117725fdeefe31c` were not present in the fresh clone.
This continuation does not claim to have recovered those Git objects or the old
full-validation log.

The source and test text were restored from the conversation and checked against
their previously recorded exact hashes. The restored reader matches its earlier
bytes. The original 57-case test file also matched before a fresh extension added
33 public-boundary cases. All current acceptance claims use new execution below.

| Object | Bytes | SHA-256 |
|---|---:|---|
| Restored reader | 13,492 | `72f785b880ad2236a6e068888132758b4ff316a601e2f417695d236fa1a2c034` |
| Restored original tests, before extension | 18,576 | `ab510e10bc950a1dfe0f5eaef8d9408314d227933563b864f4cb3f51f13cf595` |
| Extended tests | 23,895 | `334d161dbd03884dd8d88ce1e538f54ec9ca76e3babd9451297747399d508337` |
| Saved synthetic prototype | 21,706 | `0edfaf267a399d0f678fb64edf99a09ad5f0e03a0acfa2ef88f7cc808df2824a` |
| Saved research schema | 84,507 | `b93b6e4f98bf9d5c4986e1708d1c51c51a274698fdae0bf3aeeb1ef693d02b07` |
| Saved discovery bundle | 83,185 | `5365749b8644d783cd8ce27d9c6beffcad8ef84b69aba34fad9b34827a93a63d` |

The three supplied references were recovered with their original hashes. No new
clinical records, model weights or research datasets were acquired. The source
and research-schema identities remain distinct; no complete research receipt
instance was provided by the handoff.

## Implementation and owner boundary

The [reader](../../adapters/ctg_evidence/compatibility.py) retains exact document
bytes, distinguishes exact-byte and logical receipt hashes, and identifies the
research schema as a pinned design reference. It projects accepted numerical
waveforms through the existing technical validator. Negative receipts keep
failed-input content opaque, with envelope/binding checks and no waveform
projection. Clinical interpretation and timeline admission remain unavailable.

The [compatibility specification](../../adapters/ctg_evidence/REFERENCE_COMPATIBILITY.md)
records why a shared interpreting consumer still needs a versioned mapping:
calibration verification, transform direction, waveform artefacts, clocks,
annotation inventory, transcription status and reviewer identity cannot be
inferred from similarly named fields. The research design remains a separate
contract; the design chat can close as a received reference/design handoff.

Track 12 owns scientific components and the research contract. Track 13 owns
engineering assurance and source/clock evidence. Track 14 is a potential consumer
of separately qualified evidence. Accountable humans retain clinical review and
organisational authority; the user retains PR integration and merge decisions.
Historical D0–D2 receipts and independent discovery-spike results are unchanged.

## Current-master reconciliation

The local receiving merge preserves CTG and the already-merged observation-chart
adapter scopes in packaging, coverage, lint, typing, security and dead-code
checks. CTG coverage continues to require the exact `adapters/ctg_evidence`
parent; observation-chart coverage retains its existing nested-directory policy.
Exact-argument tests check the union. Both Conductor entries are retained.

The locked package/version set is the exact union of the two parents: 50 packages
in each parent, 51 in the merged lock. There is no new dependency for the reader.
Wheel packaging retains `tools` and `adapters`; base dependencies remain empty.
Current master's Linux Tesseract workflow requirement is inherited unchanged.
Coverage floors, zero typing debt and existing historical-source safeguards are
not relaxed.

## Fresh validation

The existing supported Python 3.15.2 interpreter is used. The locked validation,
test, lint and assurance extras were installed without changing their versions.
An initial offline sync could not find every wheel locally; normal locked sync
then completed. This was dependency installation, not a model/data acquisition.

| Check | Observed result |
|---|---|
| Compatibility tests | 90 passed |
| Reader coverage, branches enabled | 100.00%; 161 statements and 80 branches, no missing or partial coverage |
| Focused Ruff, format, ty and strict basedpyright | Passed; zero strict typing diagnostics |
| Integration contract tests | 95 passed; zero strict typing diagnostics |
| Repository validation | Passed |
| Full local validation | Exit 1: 4,696 passed, 52 failed, 12 skipped; 4,760 collected; 148.99 seconds |
| All CTG tests within full validation | 145 passed: 90 compatibility, 17 digitisation, 38 receipt cases |
| Full coverage with branches enabled | 94.23%; unchanged 90% aggregate floor reached |
| Full validation before pytest | Ruff, format, ty, basedpyright, zero typing baseline, security, Vulture, gremlin-source check, repository and benchmark validation passed; all 7 deterministic regression cases passed |
| Hosted current-head acceptance | To be observed after the authorised push; earlier #230 success is not acceptance of this continuation |

Full local log SHA-256:
`34c40a40eb81c2d3c28cad1650b53afed449e7fda4c8c2b49353590ef2d1983f`.
The 52 failures remain confined to the existing prospective primary/server/study
session and Unix HTTP capture tests. Direct socket creation raises
`PermissionError: [Errno 1] Operation not permitted`; dependent synthetic session
children consequently cannot establish transport. These test and runtime sources
are unchanged from receiving master. No failure was suppressed or made a skip,
and the full local run is recorded as failed. The supported hosted runner remains
necessary for a passing full gate.

`git diff origin/master --check` passes. The raw two-parent merge diff also
contains pre-existing whitespace in master's two immutable synthetic PDF files;
both files remain byte-identical to master and were not reformatted. Existing
repository attributes enforce LF for the pinned JSON fixtures on every platform.

The first extension run had one test assertion mismatch: Python 3.15 parsed a
deep non-receipt array far enough to reject its root shape, while the test expected
only a JSON-recursion rejection. The test now accepts either precise public
rejection without assuming a universal parser-depth limit. Production code was
unchanged; all 90 cases then passed.

The previous local-only result (57 new tests passed; full run 4,001 passed,
52 failed and 11 skipped; 93.79% aggregate coverage) remains a historical report.
Its absent log is not presented as fresh proof, and it is not pooled with this
continuation's validation.

## Review and publication

Independent agent review covers the new public-boundary tests and the receiving
scope union. The two automated review suggestions on the original producer were
checked against source: `_finite` already rejects booleans, including through a
self-consistently rehashed public preparation probe; affine sample positions
remain within the rectangle whose four corners are checked before extraction.
No producer change was justified by those suggestions. Review-thread disposition
does not grant clinical authority or substitute for hosted validation.

The local Git CLI has no push credential. Publication uses the connected GitHub
service, preserving each reviewed Git tree and the receiving merge's two parents;
commit metadata may therefore produce different local and remote commit IDs.
The owner response records the observed publication identities and hosted results,
which remain bound to their exact source revision. No PR merge or release is
performed by this work.
