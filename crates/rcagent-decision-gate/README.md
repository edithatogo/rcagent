# Optional DM02 Rust gate

This executable adapts the shared, dependency-free
[`evidence-gate` policy](https://github.com/edithatogo/repository-standards/tree/0de3d897364a89a327e19085e9a33e0cc588f3ec/crates/evidence-gate)
to rcagent's existing DM02 result validator. Cargo pins that complete revision.
It implements no model, solver, evidence parser or second result validator.
The existing Python gate remains an independent, frozen comparison oracle.

## Boundary and use

The trusted broker can opt in by setting `ContractContext.rust_gate` to a
`tools.rust_decision_gate.RustGate` containing an absolute executable path and
its independently recorded SHA-256. Build and qualify the binary before
configuring it; no environment variable or provider response enables it.
The ordinary Python validation path remains the default.

`validate_result` first performs its existing schema, source-byte, task/view,
identity, calibration and authority checks. Only eight checked Boolean facts
reach the executable, in this order:

| Bit | Meaning |
| --- | --- |
| 0 | Hard review required |
| 1 | Source conflict |
| 2 | Privacy veto |
| 3 | Authority veto |
| 4 | All required evidence valid |
| 5 | Calibration requirement satisfied |
| 6 | Uncertain |
| 7 | Eligible for a bounded continuation |

The command is `rcagent-decision-gate rcagent-dm02-gate-v1 00001100` for a
valid, calibrated candidate without a veto or continuation capability. It
prints exactly `candidate_for_review` and a newline. Malformed input fails;
unknown inputs never receive permissive defaults. DM02's current validator
encodes incomplete/failed answers in bit 4 and retains its existing `False`
uncertainty argument. Introducing an additional uncertainty source requires a
separate contract change; a missing model answer is not a negative finding.

Privacy or authority vetoes abstain; review or conflict escalates; invalid,
uncalibrated or uncertain evidence abstains; only then can an independently
eligible step continue. Every outcome is advisory. The gate does not establish
source truth, clinical safety, permission, or an evidence claim's entailment.

Once configured, missing or mismatched binaries, timeouts, process errors,
unexpected output and disagreement with the Python oracle invalidate the
result with a `policy.rust_gate_*` diagnostic. There is no silent fallback.
Only the eight bits leave the validator, without identifiers or source data.
The subprocess receives an empty environment and closed standard input.
The broker must own a trusted local executable; its digest is an identity
check, not a sandbox or protection against concurrent filesystem tampering.

## Explicit explanation and bounded what-if

The separate command
`rcagent-decision-gate rcagent-dm02-explain-v1 01001100` emits exactly one
ASCII line: `evidence-gate-explanation.v1`, `escalate` and `source_conflict`,
separated by tabs and followed by a newline. Multiple reasons use commas in
the provider's stable order. The original v1 command and output are unchanged.

The existing DM02 Python module exposes the read-only caller API:

```python
from tools.decision_model_contracts import explain_result

report = explain_result(
    result,
    request,
    context,  # trusted broker context, including its configured RustGate
    capability,
    hypothetical_changes={"source_conflict": False, "eligible_continue": True},
)
```

This reuses the validator's checked facts and compares each native disposition
with the unchanged Python oracle. It does not silently enable the optional
binary. An inadmissible request, including an actual privacy or authority veto,
stops before native assessment or hypothetical evaluation. An unavailable or
failed answer remains invalid required evidence; it cannot become a negative
finding. Missing configuration, bad native output, execution failures and
policy disagreement remain explicit `explanation_errors` without a fallback.
`validation_errors` retain the existing boundary's diagnostics.

The versioned report separates `baseline` from `hypothetical`. Baseline facts
are bound to the trusted task, view, source-manifest and policy hashes. The
hypothetical lists every actual Boolean change in fixed field order and its
resulting assessment. Supply at most the eight named flags, each with an actual
Boolean value; missing fields retain baseline values. At most two native
assessments run; a no-op comparison reuses the baseline without a second call.
No response, context, permission, evidence or stored state is changed.
`authorises_action` and `hypothetical_applied` are always false. Changing a
hypothetical conflict flag describes a policy consequence; it does not resolve
the conflict or satisfy a deployment or evidence gate.

Reasons describe only the selected precedence tier:

| Selected tier | Stable codes, in order |
| --- | --- |
| Privacy or authority veto | `privacy_veto`, `authority_veto` |
| Hard review or conflict | `hard_review`, `source_conflict` |
| Insufficient evidence | `required_evidence_invalid`, `uncalibrated`, `uncertain` |
| Bounded continuation | `eligible_continue` |
| Review candidate | `review_candidate` |

Each assessment says `reason_scope: selected_precedence_tier`; the eight input
facts preserve other active conditions. This is a bounded explanation of the
gate, not a proof of clinical entailment, a complete causal explanation or a
general counterfactual engine.

The related D3 API `tools.faw10_d3_decision_view.explain_decision_evidence`
replays its existing case/recipient/cutoff packet before explaining one visible
event. It returns the source version, digest and byte span plus clock status and
latest possible bounds. These are caller-declared entitlement/clock annotations,
not proof of delivery or clinical truth. Missing, future and unentitled events
share a generic answer with no echoed event identity or exclusion details.
Unknown occurrence time and conflicting clocks remain explicit. Later source
revisions cannot rewrite the earlier recipient's explanation.

## Qualification

Run the crate's `cargo fmt --all -- --check`,
`cargo clippy --locked --all-targets -- -D warnings`, `cargo test --locked`
and `cargo build --locked`. From the repository root, after installing the
existing locked `validate` extra, run:

```bash
PYTHONPATH=. uv run --no-sync python crates/rcagent-decision-gate/tests/check_dm02_parity.py crates/rcagent-decision-gate/target/debug/rcagent-decision-gate
```

On Windows, pass the executable's `.exe` suffix. The dedicated workflow builds
with Rust 1.100.1 on each actual hosted Linux, macOS and Windows runner and uses
this same checker and production subprocess adapter. Every target must compare
all 256 Boolean inputs through both protocols with the unchanged Python function
at rcagent revision `379669bbe71495bae9542cd4afa04dbd3edf7afc` and pass the 12
independently authored reason cases, including competing lower-priority
conditions. Rust unit tests also cover explicit protocol selection, positional
parsing and malformed inputs. A failure on one target does not cancel the others.

Each `rust-decision-gate-parity-<OS>-<architecture>` artifact contains `compiler.txt`
with the actual compiler/host triple and `parity.json` with observed operating
system, machine, Python, binary, oracle and provider identities. It also retains
the exact tested debug executable in `native.tar.gz`, with those two receipts,
`checkout.txt` (actual checkout commit and tree, one per line) and the standard
member digest list `SHA256SUMS`. The executable digest must equal the existing
parity receipt before archiving; `native.tar.gz.sha256` identifies the archive.
The standard tar format preserves its executable mode across artifact storage.

The same job extracts the archive with Python's standard-library data filter,
checks every member against its original bytes and runs this same parity checker
through the production adapter again. `roundtrip-parity.json` must equal the
original receipt, including binary identity, all 256 cases in both protocols
and the 12 independent reason cases. No alternative binary or checker is used.

Keep the artifact with its exact workflow run and source revision. The archive
is a finite-retention CI package, not a signed release or automatic installer.
A trusted broker still supplies its own explicit path and independently checked
digest; downloading the package never changes runtime defaults. A matrix label
is not a receipt: only successful execution qualifies its observed host target.
Other hardware, installation on user devices and distribution rights require
their own evidence.
The context pack records completed and pending target qualification separately.

The ordinary Quality workflow still owns Python contract, typing, security and
coverage gates. A source declaration of Rust 1.74 is not an MSRV test result;
performance, model, clinical and operational deployment remain unqualified.

The [original reconciliation](../../conductor/reconciliation/20261214-neurosymbolic-reuse.md)
and [explanation continuation](../../conductor/context-packs/dm02-explanations.md)
record the bounded rollout and remaining work. Disable the optional broker
configuration to withdraw this experiment; preserve all failure receipts.
