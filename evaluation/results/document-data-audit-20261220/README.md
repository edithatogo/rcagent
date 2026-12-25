# Document dataset metadata audit — 20 December 2026

This increment completes a **metadata-only split audit** of both original PubTables-1M filelist archives. It does not admit image/table payloads or qualify an OCR, layout, table, retrieval or clinical model.

## Executed evidence

The exact dataset revision is `bsmock/pubtables-1m@35b1c097807e0b07ec5313879b85956b7b3890db`. Both archives matched the publisher's LFS SHA256 and byte size before traversal and their bytes were checked again afterwards. The author [card](pubtables-card.md) declares CDLA-Permissive-2.0; the [Microsoft implementation](https://github.com/microsoft/table-transformer) links this author distribution. See [the full licence](https://cdla.dev/permissive-2-0/).

| Filelist | Train instances / parents | Validation instances / parents | Test instances / parents |
| --- | ---: | ---: | ---: |
| Detection pages | 460,589 / 227,608 | 57,591 / 28,655 | 57,125 / 28,291 |
| Structure table crops | 758,849 / 321,553 | 94,959 / 40,286 | 93,834 / 39,822 |

Every row in all eight lists was visited: 3,045,894 filelist entries, representing 575,305 distinct detection-page entries and 947,642 distinct table-crop entries. Image lists repeat those instance identities and are **not additional independent examples**. All eight lists had zero malformed or duplicate entries, and each image inventory exactly matched the union of its three split inventories.

Exact PMC parent IDs had zero overlap across train/validation/test within either task and zero cross-task overlap between different splits. Matching splits share 190,137 train, 24,005 validation and 23,573 test parent IDs between detection and structure. Thus the two tasks cannot be treated as independent corpora. Filename grouping does not establish independence of related papers, absence of near-duplicate pages or absence from pretrained-model training.

The structure lists contain 401,661 distinct PMC parent IDs. The publisher's 401,733 full-PDF annotation-file count concerns a different source product; this audit did not inspect those annotation payloads and does not silently equate the two denominators.

[observed/summary.json](observed/summary.json) retains per-list byte/identity fingerprints, full counts, overlap counts and fingerprints, runtime and explicit limitations. [observed/acquisition.json](observed/acquisition.json) retains selected HTTP headers and exact download identities. [observed/plan.json](observed/plan.json) was written before the successful acquisition/audit. Its source SHA256 is `8dd538db8636193d9381a9b9a79ba47d81f7bbe17d7bade8bbd83336921e511f`; the corresponding executed script is [audit_filelists.py](audit_filelists.py).

The observed Linux x86_64/Python 3.12.16 metadata traversal took 16.453 seconds and reached 552,497,152 bytes peak process RSS. These measurements include metadata parsing/grouping and **are not document-extraction, laptop or GitHub runner measurements**. Five synthetic unit tests passed following the initial missing-implementation failure. Those checks are engineering evidence, not five empirical dataset examples.

Two earlier acquisitions completed with matching archive hashes, but their local files were lost when the executor reset before any split audit. They remain separate incomplete attempts. The third, already running local attempt completed; no failed attempt was reclassified as a successful run. The raw archives remain outside the repository. No image/annotation payload or model weights are included.

## Reproduction

On a Linux or macOS Python 3.12 environment, use previously unused directories:

```sh
python3 -m unittest -v test_audit_filelists
python3 audit_filelists.py --source-dir /tmp/pubtables-raw-new --output-dir /tmp/pubtables-observed-new
```

The script downloads only the two fixed public filelists (15,530,407 bytes total), verifies their exact identities, reads regular archive members without extracting archive paths, preserves invalid/duplicate rows in denominators, and refuses existing output/work directories. Its fixed historical plan describes the executed local attempt; a future hosted receipt must keep its own run identity and must not replace these local observations.

## Other dataset findings

[source-review.json](source-review.json) retains precise candidate revisions, access observations and limitations. [vidore-rights.md](vidore-rights.md) records two inaccurate FDA rights descriptions in ViDoRe metadata and the primary Springer CC-BY-4.0 evidence resolving those two books. The pinned metadata bytes were fetched and hashed but not decoded natively; Dataset Viewer observations are explicitly unpinned. Original document content, qrels and query payloads were not admitted or evaluated.

OmniDocBench's research/non-commercial terms and source rights remain a separate admission gate. Its handwriting category is not an executed handwriting qualification. Docling-DPBench's short card has conflicting licence fragments; no licence was chosen. The DocLang SYNTH-OCR conversion remains a training-only discovery candidate with a separate parent revision and unresolved model contamination, not an independent test set.

DE04 remains partial for actual layout/table/OCR/retrieval payload admission and evaluation. DE05 remains conditional on a demonstrated extraction/retrieval deficiency; this metadata audit makes zero model calls and does not supply one.
