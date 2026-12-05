# Exact-reference SAGO structure execution

This directory retains a measured **blank-reference** receipt, with no clinical
observations or reproduced form artwork. It is development evidence for the
[reference-layout ADR](../../../docs/adr/obs-chart-reference-qualification.md).

## Final reviewed command execution

`reference-layout.json` was produced by the actual `inspect-reference` CLI on
the final reviewed producer. The command exited zero and created the output
exclusively. Its SHA-256 is
`845dccd5e687e6ee993c9358d8b86d878b710f929a72ff532bf9f41e765d7bcc`.
The receipt's two implementation hashes match the producing modules:

| File | SHA-256 |
| --- | --- |
| `layout_models.py` | `7f4d476cd24d7b9bde3a5a14948e5c9b5bb712972965a5f39cf89a77f20ca7eb` |
| `sago_reference.py` | `979939c8ee11909b140dc65a4519193f0bc9602956c664dfdae4ed37338fbbcc` |

Reproduce from the repository checkout with the locked `obs-chart-reference`
extra installed and the pinned public source supplied separately:

```bash
uv run --no-sync python -m adapters.obs_chart_evidence inspect-reference \
  --public-reference --pdf /tmp/official-sago.pdf \
  --output /tmp/sago-reference-receipt.json
```

## Preserved development execution

`reference-layout-development.json` was produced by an actual offline call to
`inspect_sago_reference` on the unmodified public CEC source. Its SHA-256 is
`5c7759b1a6d19ff9ed58d286bc342e1d266d31bfab1b0af03c2a0b92fa6a2461`.
The source PDF is not included: its identity, bytes, profile, runtime versions,
implementation hashes and measurements are in the receipt. This first run
predates the later concrete-exporter validation hardening. Its implementation
hashes identify that development state and must not be relabelled as final-source
execution. The final reviewed command run above retains the same measured
geometry with the new implementation identities.

## Observation

- Two physical pages had the expected dimensions, crop/media boxes and zero
  rotation. The first rendered at 2268 × 1684 pixels, scale two.
- Measured 22 cardiorespiratory and 25 neurological/temperature boundaries
  establish 21 and 24 columns respectively. Their clocks remain independent;
  no timezone is inferred.
- All eight printed anchors matched their own expected positions. The probe
  measured 19 BP and 15 temperature horizontal guides. The deliberately dashed
  37°C guide was at y=774 pixels, dark fraction `0.49939540507859737`.
- Runtime: Python 3.15.2, pypdfium2 5.13.0, PDFium 153.0.7999.0, Pillow 13.0.0,
  OpenCV 4.13.0 (distribution 4.13.0.92) and NumPy 2.5.4 on Linux.

The receipt fixes clinical input and observation extraction to false and its
status to `reference_structure_verified`. It does not authenticate execution,
prove the whole page's pixel identity, classify patient marks, validate policy
applicability or qualify clinical use. Eight short source identifiers/anchors
are retained; full text, PDF bytes and rasters are excluded.

## Development calibration and test separation

Initial exploratory thresholding at luminance <130 missed antialiased rules,
measuring 19/23 vertical boundaries. On the same known source, <160 with at
least 0.80 vertical occupancy measured the expected 22/25. Horizontal inspection
also identified the dashed temperature guide. These are retained development
calibration findings, not performance on an unseen evaluation set. Their
acceptance constants are bound by the receipt's configuration digest.

Original unbranded grid fixtures test missing, extra, displaced and smeared
rules. Mock PDF runtime tests exercise admission, page/anchor validation and
cleanup contracts. Neither those mocks nor a JSON replay proves native reference
execution. The actual run above has its own source/runtime/implementation
identity and does not establish handwriting accuracy.

See the [Conductor continuation](../../../conductor/reconciliation/20261202-obs-chart-reference.md)
for receiving, review and validation status. The original published source is
available from the URL in the receipt; obtain it separately under its own terms.
