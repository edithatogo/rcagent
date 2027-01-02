# E2 bounded mutation results

The frozen fourteen-target gate passed in attempt 1. All fourteen unmodified
baselines passed, all fourteen mutant syntax checks passed, and each mutant
failed its exact selected named test under the prespecified classification.
There were thirteen assertion failures and one unexpected pedigree-domain
failure. No target survived, timed out, failed setup, failed syntax, skipped its
selected test, or failed to match its frozen substitution.

The original protocol targets contributed twelve kills from twelve targets;
the two additional reviewed oracle controls contributed two from two. These
are fourteen deliberately selected functional faults, using thirteen distinct
named tests. Both oracle controls reuse the paired sixteen-person synthetic
family at seed 27183. They do not provide fourteen independent observations
of clinical families or a general mutation-coverage estimate.

## Immutable inputs and execution

| Input | Exact identity |
| --- | --- |
| Production source | `5b1849dd56059c9b2ac2d155174824d413445c43` |
| Amended generated tests | `9c212b546e4b615f462122a3b1907069e2c39d0d` |
| Frozen fourteen-target manifest SHA-256 | `e06754f8c6c1b483205a7343fc058d55660c19cdd8964aad32afb5445a39f7f2` |
| Runner SHA-256 | `40ab9e9789287df2789cdcb25d8664736e81204aef3e0fcfa04e01dccb75072f` |
| Result summary SHA-256 | `20e9c25800021fc5f9f46138f317b046c97058789f29ff66484ca809e66f6680` |
| Node runtime | `v24.24.0` |
| Installed Mermaid and core | `13.0.0` and `13.0.0` |
| Installed JSDOM | `31.3.0` |
| Python runtime | `3.12.16` |

The runner checked the complete effective ninety-two-file package inventory
before executing tests. Each target used a fresh isolated copy with linked
existing dependencies. Actual execution completed at
`2027-01-02T07:46:23.418290+00:00`; the environment receipt and every subprocess
receipt retain their own timestamps. The longest observed phase was 6.1264
seconds, within the frozen 60-second subprocess limit. This timing is an
execution check on one host, not a performance benchmark.

## Observed detection

Every row had a passing unmodified baseline and a successful mutant syntax
check. `A` means the selected test failed with `AssertionError`;
`D` means it failed with the allowed `PedigreeInterchangeError`.

| Target | Frozen fault | Observed named-test failure | Class |
| --- | --- | --- | --- |
| M01 | Disable globally unique IDs | The invalid duplicate-ID document was accepted: `true` versus expected `false`. | A |
| M02 | Disable canonical cycle rejection | The error no longer had the required canonical cycle diagnostic; a downstream parental-role error did not satisfy the predicate. | A |
| M03 | Disable reduced-export loss acknowledgement | Export did not produce the required refusal. | A |
| M04 | Disable analytical loss acknowledgement | The required exception was absent. | A |
| M05 | Disable aggregate-identity rejection | The required aggregate rejection was absent. | A |
| M06 | Include non-genetic assertions in autosomal analysis | The formerly accepted input reached the autosomal arity guard and raised a domain error. | D |
| M07 | Disable explicit hypothesis-selection requirement | The required selection exception was absent. | A |
| M08 | Disable unresolved-consanguinity rejection | The required unresolved-ancestry exception was absent. | A |
| M09 | Misclassify a notation conflict | Aggregate status became `partial` instead of the expected `violation`. | A |
| M10 | Bypass the native measurer | Both native measurement operations were no longer used. | A |
| M11 | Ignore the native ID prefix | Child title/description IDs used the document prefix rather than the exact host prefix. | A |
| M12 | Change SVG whitespace policy | Label elements no longer had the required XML `space="preserve"` policy. | A |
| M13 | Redirect output child and endpoint coherently | The amended canonical-source check detected output child `P01` versus supplied child `P02`. | A |
| M14 | Change returned ranks for Q-prefixed IDs | Inverse-normalized node/edge/union geometry differed after the frozen same-length renaming. | A |

The M06 classification follows the pre-execution clarification recorded in the
frozen manifest: failure of the exact named test through an unexpected
pedigree-domain exception is a kill. It is reported separately from assertion
failures. The mutation did not silently produce accepted incorrect analytical
rows; it made a supported input fail downstream. Test execution stops at its
first failed assertion or unexpected exception, so this study does not claim
that every subsequent assertion in each selected test was exercised under the
mutant.

## Evidence and review

`attempt-1/` retains the frozen manifest, environment, runner stdout/stderr and
summary. Each `M01`–`M14` directory retains baseline, syntax and mutant commands,
timestamps, durations, exit codes, complete stdout/stderr digests and bytes,
the full mutated source and its result classification. No failed mutation
receipt was discarded.

The runner author re-read the raw diagnostics after execution
and verified all forty-two phase receipts, both streams for each receipt and
all fourteen mutated-source hashes against the frozen expectations. That
verification found no mismatch and is recorded in
`review/post-execution-verification.json`; it is explicitly labelled author
verification. The receiving integrator's separate pre-execution review of the
runner, manifest, inventory, timeout handling and denominator found no material
issue; its bounded disposition is recorded in
`review/pre-execution-panel.json`.

The receiving integrator also independently verified all forty-two phase
receipts' stdout and stderr bytes and SHA-256 digests, finding zero mismatches.
That reviewer read the actual M06 domain failure, M13 canonical-child assertion
and M14 inverse-normalized rank assertion and found no material issue within
the frozen scope. The summary and manifest identities, exact review scope and
limited inference are retained in `review/post-execution-panel.json`.

The two original oracle findings and the actual in-memory endpoint probe are
retained under `review/`. The earlier 102-pass generated run remains available
with its original weaker-oracle scope. Its results were not reclassified as
evidence for properties added by the amendment.

These findings support sensitivity to the fourteen frozen functional faults
at the stated revisions. They do not establish clinical correctness, general
parser robustness, all layout cases, human usability, security properties or
complete release readiness. Those endpoints require their separately retained
programme studies and receiving gates.
