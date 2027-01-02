# External synthetic trio development pilot

This reuses one public MIT-licensed pypedigree input and paired reference PNG from
commit `3254662e3a0e8b05751e736911ad50a76d54848c`. The full notice is retained in
[LICENSE.pypedigree.txt](LICENSE.pypedigree.txt). [The source manifest](source-manifest.json)
records exact upstream blob identities and the inspected synthetic-provenance statement.

The existing rcagent 0.3.2 implementation passed **eight assertion groups on one
case**: independent person/edge/finding expectations, preserved external IDs and
sex mappings, no invented gender/assigned-sex/union, canonical round trip,
mandatory loss acknowledgement, identical six-column export, and deterministic
three-person SVG output. [The receipt](observed/receipt.json) retains source hashes
and complete import/export loss diagnostics. This is a development pilot and is
excluded, with all family variants, from held-out E1–E5 evaluation, including agent interpretation; it does not complete E3 or E4.

The upstream file has a `.ped` suffix but contains exactly six categorical columns.
The pilot explicitly treats it as the implemented FAM subset. It does not test
PED genotype columns or quantitative traits. The reference PNG was produced by
pypedigree and depicts an open square father, open circle mother and filled circle
child. It is a comparator reference, not independently adjudicated clinical gold.

The plugin deliberately imports neutral diamond glyphs and stores external sex
in mappings; it does not invent supplied gender or sex-assigned-at-birth observations.
Its display therefore differs from the reference. Semantic round-trip success
must not be described as image equivalence or complete notation conformance.

No pypedigree code was executed. No browser qualification, numerical kinship
calculation, agent interpretation or human study was performed. The generated SVG
contains canonical source and is unsuitable for an image-only E5 condition.

Reproduce from a checkout with the clinical package dependencies installed:

```sh
node conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/pilot/run-pilot.mjs packages/mermaid-clinical-diagrams /tmp/pedigree-pilot-fresh
```

The output directory must not already exist. Original outputs remain under
`observed/`; execution writes new evidence rather than overwriting them.
