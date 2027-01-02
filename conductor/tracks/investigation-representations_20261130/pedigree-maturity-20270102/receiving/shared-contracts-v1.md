# Initial CM01 shared-contract receiving proposal

**Historical D proposal before PR #397 arrived.** The initial 29-export design below was not implemented or qualified. The later, explicit decision in [shared-contracts-v2.md](shared-contracts-v2.md) selects the incoming 32-export candidate design and records its deliberate change to the unreleased conformance API. This document is retained to show the decision history.

**D selects A's existing 0.4.0 public contract as the compatibility boundary for the next receiving increment.** Canonical schema 0.3.0, its 18 exports, existing profiles, source preservation and operation-specific admission remain unchanged. B's distinct 14-rule source map and stricter analytical route are retained with their own evidence. Their same-name functions are not interchangeable.

This is a receiving decision, not a report of a completed combined implementation. The observed handoff patch failed `git apply --check` against A `2cb726ef8a58882d651c032b64a408ca42aab49c` at `src/index.mjs`, `index.d.ts` and the packed consumer. Copying B's older 0.3.2-era package or declarations over A would discard native/type work.

| Boundary | A preserved behaviour | B distinct behaviour and receiving action |
| --- | --- | --- |
| Conformance | `source-preserving-canonical-v1`, `nsgc-2025corr-assertions-v1`; results/status/structuralValid | `nsgc-2025corr-source-assertions` revision 1; diagnostics/state/structuralValidity; keep separately named internal evaluator initially |
| Admission | Validation operation for source conformance | Export operation in B; do not silently change A's admission contract |
| Analysis | `autosomal-dag-v1`; declared unrelated-unobserved missing parents; existing selection semantics | `explicit-diploid-autosomal-v1`; complete parents/founders and stricter MZ requirements; retain internal to distinct kinship2 request/result adapter |
| Reduced interchange | Existing categorical functions unchanged | Receive named profiles through separate functions first; preserve exact loss receipts and canonical sidecars |
| Public inventory | 18 existing exports | 11 proposed new engine/interchange symbols, 29 planned total; this is not a tested inventory |
| Phenopackets | Reduced component scope | B actually qualifies 2.0.0 at `dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae`; proposed registry 2.0.2 remains unqualified |

Before B production acceptance, reproduce and address the reciprocal review risks: B's missing unresolved-consanguinity guard and A's missing MZ-founder assumption-conflict guard. These are source-review findings until discriminating execution proves the behaviour. Retain all A negative declaration controls, add distinct B types, and qualify the actual combined installed package and all-production typing. No baseline error allowance is introduced.

The 2025 correction's paragraph ordinals differ across the two source maps. Indexed primary text confirms the relevant donor/gestation and pregnancy-outcome corrections, but a direct PMC read returned a browser-check shell. Preserve both maps; reconcile DOI/edition and stable figure/example or statement anchors before changing locators. Do not relabel 12 plus 14 overlapping rules as 26 independent requirements.

The machine record lists exact proposed symbols, pins, observed incompatibilities and required regressions. No generated-family or reader scoring should be represented as qualification of an unreceived combined contract.
