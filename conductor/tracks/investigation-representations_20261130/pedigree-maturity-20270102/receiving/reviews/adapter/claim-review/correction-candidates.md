# Narrow claim-review correction candidates

Two concrete documentation candidates. All proposed edits are confined to this sidecar; no shared file was changed and no adapter test was run.

Reviewed HEAD context: 50e0cbdb1a0530d054480a71826d1701d2deb1af. The reviewed manuscript was modified and the three receiving files were untracked. The actual reviewed bytes are identified by the SHA-256 values in input-manifest.json; HEAD alone does not identify these drafts.

## CLM-01 — Complete the SVG disclosure inventory

Keep the reading alternative in the visible inventory: the renderer draws it. Add the accessibility-bearing fields that also retain content outside the canonical source metadata. The root description duplicates the reading rows, and title/aria-label fields retain additional supplied text.

**receiving/artifact-disclosure-maintenance.json**, /disclosure_inventory/0/hidden:

```json
[
  "full supplied canonical source metadata",
  "non-visual SVG title/description text, including the root description that duplicates the reading rows",
  "per-element aria-label text"
]
```

**receiving/artifact-disclosure-maintenance.md**, replace its first SVG-disclosure sentence with:

> SVG disclosure covers visible symbols/labels and the visible reading alternative, plus full canonical source metadata, the root SVG description (which duplicates the reading rows), and the retained title and per-element accessible-label text.

Evidence: renderer.mjs at the captured source SHA 66bfe65a03b01ffc8cb77bef21fb3e0460153cff0d6cf78b5e2c19439bcd9a9c; root title/description at lines 194–201, visible reading rows at 265–267, separate canonical metadata at 269–271, and per-person accessible labels at 104–106.

This is a disclosure-channel inventory correction. No rendering or adapter change is proposed.

## CLM-02 — Distinguish content checks from platform immutability

**Manuscript.md**, release paragraph: replace

> tag identity, immutable asset checks and installed-consumer tests.

with

> tag identity, recorded asset-digest and no-overwrite checks, and installed-consumer tests.

**receiving/artifact-disclosure-maintenance.json**, /remaining_PM_D02/1:

> Verify the exact tag/source and recorded asset digests; record platform-enforced immutability only if the repository/release locking state is separately observed.

The helper checks sizes, digests, tag/source identity and uploads only missing assets. The existing distribution policy separately requires observed repository/release locking before an immutability claim. The current wording can conflate those properties. The proposed text adds no workflow change or requirement to enable a new platform feature.

Evidence: clinical-pedigree-release.mjs at 5883bbb53e293b0657d0e3555750d31bc1eeddaa3e9e78dffe5aa757d35d0087 (lines 55–81 and 163–168); distribution.md at 570663f8d8b1d7bd4dbf29dfefc96a42d90cbf7e15c58e78c0a1870d0646bebb (lines 136–141).

## Separate attribution correction

See attribution-correction.md and attribution-correction.json. The live draft/no-assets and queued-run observations came from parent D actual connector inspection. The earlier reviewer label of a user-reported claim was inaccurate. Current manuscript wording already credits D.

No additional correction candidate was identified in adapter-reuse-decision.json, the manuscript adapter paragraph or Declarations within this narrow scope. This is not a broader acceptance or scientific-validation statement.

## Reviewed-source identities

| File | SHA-256 |
| --- | --- |
| manuscript/Manuscript.md | e33c3af50443d4e288412d00f586f9177eceb7371e19e824719bb7fbbb799492 |
| receiving/adapter-reuse-decision.json | 98c1b627c620b9614f98d3536c48967dfd1828292c7c715700a2b187f3dae581 |
| receiving/artifact-disclosure-maintenance.md | eb4ba63250bc2a42a0b8642e02eb63043b3733efef9dd7719897a5a29d50ab73 |
| receiving/artifact-disclosure-maintenance.json | 487009e122484bfa909343f99082757eb31a38c95848b08409b0298b927444eb |

All four reviewed inputs remained byte-identical through the final read-only check.
