# Optional DM02 Rust gate

This executable adapts the shared, dependency-free
[`evidence-gate` policy](https://github.com/edithatogo/repository-standards/tree/690b81aabd23c0cfd99ef2b3a230807ac207e5e7/crates/evidence-gate)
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

## Qualification

Run the crate's `cargo fmt --all -- --check`,
`cargo clippy --locked --all-targets -- -D warnings`, `cargo test --locked`
and `cargo build --locked`. From the repository root, after installing the
existing locked `validate` extra, run:

```bash
PYTHONPATH=. uv run --no-sync python crates/rcagent-decision-gate/tests/check_dm02_parity.py crates/rcagent-decision-gate/target/debug/rcagent-decision-gate
```

The dedicated workflow uses Rust 1.100.1 on Linux x64 and compares every one of
the 256 Boolean inputs with the unchanged Python function at rcagent revision
`379669bbe71495bae9542cd4afa04dbd3edf7afc`. It records the binary, oracle and
provider identities. Rust unit tests cover positional parsing and malformed
inputs. The ordinary Quality workflow still owns Python contract, typing,
security and coverage gates. A source declaration of Rust 1.74 is not an MSRV
test result; other native platforms, performance and deployment are unqualified.

The [Conductor reconciliation](../../conductor/reconciliation/20261214-neurosymbolic-reuse.md)
records the bounded rollout and remaining work. Disable the optional broker
configuration to withdraw this experiment; preserve all failure receipts.
