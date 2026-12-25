# IAM source-data licence and attribution

This directory uses the **IAM Handwriting Database 3.0** from the official author-authorised migrated release, Zenodo record **19003721**, record revision **4**:

- Record: https://zenodo.org/records/19003721
- Raw record API: https://zenodo.org/api/records/19003721
- Licence: **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**.
- Licence source: https://creativecommons.org/licenses/by-nc/4.0/legalcode.txt
- Exact retrieved licence text: `sources/CC-BY-NC-4.0-legalcode.txt`.
- Authors: **Urs-Viktor Marti and Horst Bunke**, University of Bern.
- Requested citation: U. Marti and H. Bunke, “The IAM-database: An English Sentence Database for Off-line Handwriting Recognition,” International Journal on Document Analysis and Recognition, volume 5, pages 39–46, 2002. https://doi.org/10.1007/s100320200071
- The publisher describes the source text as coming from the Lancaster-Oslo/Bergen Corpus and provides its bibliography in the retained record.

The record was migrated in September 2026; the underlying database publication is November 2002. The retained record explicitly states migration with the original authors' permission, open access, and CC-BY-NC-4.0. This experiment is **noncommercial research only**. It does not approve commercial use, product integration, corpus-wide redistribution, training or fine-tuning.

## Per-path data restrictions

The repository's code licence does **not** relicense these source images, transcriptions or derivatives.

| Paths/data | Applicable scope |
| --- | --- |
| `selected-images/*.png` | Original selected publisher line-image bytes; CC BY-NC 4.0 |
| `sources/largeWriterIndependentTextLineRecognitionTask.zip` | Official task split archive; CC BY-NC 4.0 |
| `metadata/forms.txt`, `metadata/official-splits/*.txt`, `metadata/lines-format-header.txt`, `metadata/selected-line-annotations.txt` | Publisher source metadata/annotations or explicitly identified subsets; CC BY-NC 4.0 |
| Source transcription/annotation fields in `metadata-admission.json`, later plan/result JSON and derived OCR text | Source-data fields/derivatives retain CC BY-NC 4.0 |
| Later OCR `processed.png`, raw TSV, transcript and line records | Adapted/source-derived research artifacts; CC BY-NC 4.0 |
| `sources/zenodo-record-19003721.json` | Exact public metadata snapshot; the dataset rights it declares remain operative |
| `sources/excluded-hf-Teklia-IAM-line-README.md` | Excluded mirror metadata receipt only; its MIT tag is not an IAM image/transcription licence |
| Experiment/acquisition/test Python code | Repository code licensing, separately from the data above |
| Installed Tesseract/English traineddata | Separate Apache-2.0 notices and exact runtime identities in the retained modality runtime receipt |

Only the fixed eight official-test line images are candidates for this bounded evaluation. No unselected image is retained or decoded. The full official line archive is streamed once for its publisher checksum and local SHA256; it is not redistributed here. The full ASCII archive/lines file is task-local and hash-bound; only needed lineage metadata and selected annotation rows are retained in this directory.

Source PNG bytes and selected raw annotation-row bytes remain unchanged. The declared reference text view replaces each publisher `|` word delimiter with one ASCII space. Any OCR preprocessing, deskew, rectangles, text or confidence records are derivatives, with their exact transforms and hashes reported; no image transcription or label repair is concealed.

The official train/validation/test line, form and writer identities are audited. The installed recognizer's training membership is unknown. There is no claim that this sample is unseen by the pretrained model, a clinical dataset, representative of all handwriting, or a commercial-use admission.
