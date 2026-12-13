# Frozen thermal-slip OCR development set

This directory contains **14 declared cases and 13 unique source images**,
authored and generated before executing the new OCR evaluation. The controlled
post-OCR pH corruption case reuses the clean image, retains its source truth,
and is scored separately from native OCR results.

Manifest SHA-256:
`62fa5c91795087ee06eaccd0bfb1daf2650012e96246cdcea2db43c55505a1a8`.
The exact image identities, authored text, fixed transformation recipes and
literal expected fields/metadata are in [manifest.json](./manifest.json).
All images are generated synthetic data. This is a visible development set
with one shared single-column layout, not a clinical or vendor-layout holdout.

The additive authoring helper is
`tests.fixtures.synthetic_blood_gas.generate_evaluation_manifest(new_directory)`.
The production evaluator reads the committed files directly; it does not
import the helper or construct expected values from its consistency functions.
Do not overwrite this version after inspecting recognition outcomes. A changed
recipe, image or expected answer requires a new explicitly identified set.

From the repository root, execute all declared cases into a new directory:

```bash
uv run --no-sync python -m adapters.blood_gas_evidence evaluate evaluation/blood-gas/thermal-development-v1/manifest.json --output blood-gas-development-run
```

Retain the complete output, including failed cases, source/processed images,
raw TSVs when produced, receipts, scores and runtime observations. The report
separates native OCR from declared injection and preserves every case's
expected-field denominator. Undefined ratios are null; correct conservative
withholding does not establish clinical verification.

The [decision record](../../../docs/adr/blood-gas-packets-and-evaluation.md)
specifies this experiment's authority and limits.

## Recorded execution

The [13 December run](./run-20261213/evaluation.json) retains every declared case,
including the blank failure. Native OCR recovered 70/76 exact field tuples;
47/76 remained useful after gates. Timestamp recognition remained weak. Read
the [engineering observation](../../../conductor/tracks/frontier-assurance_20261113/blood-gas-packets-20261213.md)
for the complete denominators, limitations and independent artifact verification.
The [post-observation HH probe](./followup-20261213/observation.json) is separately
identified and excluded from the frozen 14-case evaluation.
