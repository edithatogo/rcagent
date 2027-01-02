# Offline evidence integration: PM-R04

This research-only adapter executes the existing Align documentary APIs and the
canonical Repository Standards research-evidence verifier. It introduces no
renderer dependency, numerical engine, alternate receipt schema, model call,
trusted reviewer, publication action or paid service. The authoritative records
remain the existing requirement contract and original execution receipts.

## Source identities and rights

| Component | Exact input revision |
| --- | --- |
| Align offline core | `03ff83e050fa1e6fd6b386520e9bca4b6b4eec52` |
| Current canonical producer | `c977621e6246766c6d4c2d4f30b1fc3088dd8fb7` |
| Producer required by unchanged Align consumer | `d88303bf133e887c68a05602c462b5f8fd3f894e` |
| Project requirement input | `5daeb2e96f6fbc2cf8f0e41662226d51ddaffae9` |
| Retained release evidence | `b1c9e10a9e715bcfba53e4652d2c4236ef88f775` |
| Qualified 0.3.2 package | `4531d71676ba3725297b7332cdabbc31e09f7857` |

The pinned upstream sources are
[Align](https://github.com/edithatogo/align/tree/03ff83e050fa1e6fd6b386520e9bca4b6b4eec52)
and [Repository Standards](https://github.com/edithatogo/repository-standards/tree/c977621e6246766c6d4c2d4f30b1fc3088dd8fb7).
Their code and the project requirements are Apache-2.0; the exact upstream
licence is retained as `SOURCE-LICENSE.txt`. Producer source copies inside
attempts are immutable provenance artifacts. Execution imports the separately
checked canonical checkout, and compiles against the checked Align library.
No copied producer is maintained as a local implementation.

Only original project requirements and public software execution records enter
the Align source context. No NSGC figure, publisher text, patient record or
restricted source is imported. `public_cleared` is the host's scope-specific
admission of those project artifacts. It is not inferred from a source URL or
from an imported reviewer declaration.

The adapter source is a content-versioned addition to the input revision. Each
attempt retains exact source bytes and hashes; its receiving commit is recorded
separately by the integrator. No commit is required to contain its own hash.

## Executed methods and outcomes

`run-integration.py` verifies unchanged pinned checkouts, copies immutable source
inputs, executes the original contracts, and produces the canonical envelope
through the current producer's `definition_id`, `validate`, `verify_artifacts`
and `render_pipeline` functions. It also invokes the producer's actual CLI with
`--artifact-root`. Logs retain commands, working directories, actual times,
exit codes and expected outcomes. Existing attempts are never overwritten.

`consume-align.rs` calls the real `AlignmentDocument::from_json`, `validate`,
`digest`, `DecisionHistory::propose`, `assess`, `ReviewedSelection::from_histories`,
`coverage` and `structural_diagnostics` APIs. It creates an empty trusted-reviewer
registry and registers nobody. All six histories remain proposals.

The latest qualified adapter is retained in **attempt-3**. Earlier successful
attempts remain preserved: attempt-1 established the initial consumer, and
attempt-2 added the separate historical release envelope. Attempt-3 additionally
binds both executed historical release helpers to their retained hashes.

| Executed check | Observed result |
| --- | --- |
| Unchanged Align Rust `contracts` target | 11 passed |
| Unchanged historical Python consumer with its exact producer | Passed |
| Same unchanged consumer offered the current producer | Refused with exit 1; expected compatibility boundary retained |
| Current producer's focused research-evidence suite | 18 passed |
| Actual proposal document | 30 project requirements, six verification records, six proposals |
| Documentary assessment | Four candidates needing review; two negative records abstained |
| Reviewed selection | Zero reviewers, zero reviewed assertions |
| Changed source bytes | Abstained; invalid evidence |
| Unknown observed rights | Abstained; privacy veto |
| Duplicate JSON key | Rejected by Align |
| Changed canonical artifact identity | Rejected by the canonical verifier |

The unchanged Align consumer intentionally retains its historical pin. A
matching schema does not admit a different producer. The new adapter uses the
current producer in a separate, explicit consumer boundary; it does not rewrite
the historical consumer's constant or report its refusal as a successful current
integration.

## What the graph means

There are two real documentary inputs: the content-identified project
requirement file and the content-identified observed-verification file. These
are represented as two document editions. They are not artificial clinical
standard editions or train/calibration/evaluation partitions. No machine-model
revision, confidence score or calibration identity is manufactured.

The directed proposals connect PM-R04 and PM-D02 to their observed evidence.
The other 28 requirements remain in the source inventory without a proposed
mapping in this bounded increment. Align's coverage result concerns the six
verification records: four are unresolved and two are negative. It does not
say that 30 project requirements are complete. All full and reviewed-partial
coverage bins remain empty.

Source and span hashes establish integrity at the time of reading. Graph
connectivity, an evidence-gate candidate, a canonical envelope and passing
software tests do not establish semantic equivalence, kinship accuracy,
independent scientific approval, clinical validation or human observations.

## Separate attempt records

`attempt-envelope.json` records the actual offline integration execution and its
compatibility controls. `release-attempt-envelope.json` separately wraps the
actual retained release rehearsal, with its original completion time and all
nine original command receipts. Both use the unchanged canonical schema.

The release envelope is explicitly retrospective. It binds the package source,
release descriptor, executed helper, consumer verifier, original manifest and
three exact asset digests. The recorded rehearsal did not publish or download a
public release, and this integration does not rerun that consumer. The generated
release pipeline represents the nine commands actually present in the retained
receipt; it grants no future workflow action.

The earlier Rust extraction ENOSPC receipt is retained verbatim as
`prior-rust-extraction-failure.json`. Later successful tests do not erase that
failed attempt. The original extraction timestamp and full environment were
not captured in that short receipt; this adapter does not invent them.

Both envelopes report `scientific_status: not_assessed` and
`publication_status: not_published`. The canonical verifier's producer
authentication, durable retention and scientific-verification flags remain
false. These are local receiving artifacts until the integrator records exact
protected receiving and remote preservation. No new remote dataset storage is
created by this adapter.

## Reproduction

Use checked-out copies at the exact revisions above and an existing Python
environment with the canonical producer's dependencies. The recorded local
environment was Python **3.15.2** and Rust **1.100.1**. This is a bounded consumer
qualification, not a claim that every upstream Python/platform gate ran.

Set `CARGO_HOME` and `CARGO_TARGET_DIR` to task-owned external caches. The Rust
commands use `--locked --offline`; dependencies must already be provisioned.
The wrapper is compiled against actual Cargo-reported library artifacts, with
no new Cargo package or lockfile and no modification of the Align checkout.

```sh
python run-integration.py \
  --align-root /path/to/pinned-align \
  --standards-root /path/to/current-standards \
  --historical-standards-root /path/to/historical-standards \
  --release-root /path/to/rcagent-containing-release-commit \
  --repository-root /path/to/rcagent-containing-requirements-commit \
  --rust-bin /path/to/rust-1.100.1/bin \
  --prior-toolchain-failure /path/to/original-failure.json \
  --output /path/to/new-attempt
```

Future scientific attempts should use the same canonical producer directly and
link their existing frozen protocols and actual result manifests. They need
their own definitions and attempt identities; reusing this engineering run ID
would misrepresent their inputs and methods. Preserve original scientific
outcomes and negative findings independently of the documentary proposals.
