# Native extraction on an invented document

[experiment.json](./experiment.json) records a real native-PDF producer call and
its separately evaluated output. The frozen two-page PDF, literal reference and
rendered images are under
[tests/fixtures/native-document](../../../tests/fixtures/native-document).
Source/reference commits precede the new producer; the actual observation was
recorded afterwards. Current delivery state is in the
[Conductor checkpoint](../../../conductor/reconciliation/20261202-execution-followup.md).

The actual optional stack was Python 3.12.16, pypdfium2 5.13.0, PDFium
153.0.7999.0 and Pillow 13.0.0. Both page texts, four unique line regions and their
coarse containment/order checks matched the frozen reference. Re-rendered PNGs
matched the frozen image bytes. This is one authored document family. Its single
producer-call time is not a performance qualification.

The dependency-free replay uses `evaluate_native_document` with the frozen PDF,
both PNG witnesses, `observed.json`, `reference.json`, and the separately held
`expected_reference_sha256` value
`sha256:dcae7c9c0a8b19f22d90a7f238d925e07255cfabbfa73639e5a5d29c3ab6f3e9`.
The normal locked test environment runs this replay and adversarial cases. The
actual optional producer is `extract_native_document(pdf_bytes)`; it accepts
only this exact invented PDF and imports the installed optional runtime only
after source admission. No reference file or label is an argument to it.

The evaluator authenticates neither execution nor rendering. It checks supplied
observations, original/page byte bindings and newly constructed derivative spans.
Separate text, layout and order metrics can fail independently; byte identity
does not establish correct transcription. Native PDF coordinates are converted
at two pixels per canvas unit in the fixed zero-origin, unrotated frame. DocLang
normalised coordinates have a separate, still-unqualified mapping.

To repeat actual extraction, use a separately identified optional environment and
record its package/native binary hashes and execution outcome. The archived
observation is evidence of the recorded run, not proof of a newly installed
runtime. Other PDF bytes, scanned/OCR documents, tables and clinical records are
outside this probe's admission scope.
