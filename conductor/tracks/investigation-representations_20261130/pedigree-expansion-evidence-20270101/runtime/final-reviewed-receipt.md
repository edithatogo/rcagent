# Final independent runtime and interchange review receipt

## Disposition

**All five findings in the initial review are verified resolved for the exact
source identities below. No remaining blocker was found within this review's
runtime/interchange scope.** The initial `review.md`, `manifest.json`, source
snapshots and probe results are preserved unchanged. This final receipt is a
separate follow-up; it does not erase the original failed behavior.

This receipt qualifies local software review and normal synthetic functional
checks. It does not assert hosted browser success, whole-repository gate success,
GitHub merge, clinical validation or authorisation to use actual clinical data.
The parser/model implementation authored by this reviewer remains outside this
independent review scope.

## Findings closed

| Finding | Verified correction |
|---|---|
| R1: contradictory parental role mapping | Both PLINK FAM and Phenopackets export reject a conflicting explicit slot with `CONFLICTING_PARENT_ROLE` and the exact source role path, including when `allowLoss` is true. |
| R2: remapped IDs and unspecified roles | Canonical person IDs, parent/child endpoints and `role: unspecified` remain visible as field losses when the reduced output does not retain them. Unchanged IDs and a matching explicit role are correctly retained. |
| R3: stale legends | Selected condition partitions no longer receive the no-selection legend. Solid genetic and explicitly labelled gestational descent are both described. |
| R4: supplied versus derived symbol | An ectopic outcome rendered as a triangle retains `supplied diamond` and separately states its displayed triangle in the accessible description. Complete source metadata remains unchanged. |
| R5: validation before admission callback | A structurally incomplete clinical-labelled fixture is rejected by direct rendering and the native writer before either invokes the policy callback. The valid native rendering and operation-specific denial paths still work. |

## Independent verification

`final-probes.mjs` completed **eight named checks**, all passing. Besides the five
repair checks, it repeated canonical JSON round trips for all 12 checked-in
examples, a six-column import/export round trip with explicit mappings, and
operation-specific admission with an isolated policy-bound native Mermaid
instance. All inputs were artificial synthetic records, including records labelled
clinical solely to exercise the admission path.

The probe records source hashes before and after execution and asserts equality.
The following hashes were then checked again while copying the final snapshots.
No reviewed runtime source changed during these checks. Exact outputs and the
policy operation sequence are retained in `final-probe-results.json`.

The workflow/harness review remains as recorded initially: dynamic example
discovery, 12-example/24-render source-bound qualification, strict TypeScript
qualification, failure-artifact retention, and 135 enumerated browser cases.
The browser figure is an inventory, not an executed pass count. Root retains
responsibility for binding the final native run and receiving commit.

## Reviewed runtime identities

Paths below are relative to `packages/mermaid-clinical-diagrams/`.

| File | SHA-256 |
|---|---|
| `src/admission.mjs` | `a16677e5baa0fd056b6f8c498a7d41c6f2133bb2b81fb587a76009b184da6281` |
| `src/interchange.mjs` | `c74825e0e2b6068c327ed745633ef88c343bda101031ba375a4f0c84cf12d6fb` |
| `src/integration.mjs` | `1b7dddd94a0860f728f33fcd62ccd95aea64db923d2b32cdb3e5c1d0cda63f69` |
| `src/standalone.mjs` | `b373f8d2205733b8664ccded9db0443c6360c3bf5be9e70251810077e28484a6` |
| `src/layout.mjs` | `e9c7ec3fb0b6fe7d0349506457c0e551c2acdbaa2b1034e6a04fe03ef3382b2b` |
| `src/renderer.mjs` | `0754ace6cde620d788131e7cc20f583e61981794dc0bc6e00de46a212ab113a3` |
| `src/annotations.mjs` | `6bac2ed0e3967bb6dbc4adde29c45f089bba84f0654bcd484f00f8466e79313d` |
| `src/glyphs.mjs` | `a23c085a525c9f4c1936c37d662ddbf002b65b0516d8247d41b4cbd79d997b3e` |

`final-manifest.json` additionally records Git blob hashes, byte counts, the
inspected harness/documentation identities, and which files changed since the
initial snapshot. `final-snapshot/` contains the exact reviewed bytes. These are
working-candidate content identities; this review does not substitute a Git
ancestry assertion for root's final publication and receiving verification.

No active-repository files, GitHub records or production artifacts were edited
by the reviewer during this follow-up.
