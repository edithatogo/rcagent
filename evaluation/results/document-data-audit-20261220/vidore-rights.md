# ViDoRe pharmaceuticals rights reconciliation — 20 December 2026

The [pinned publisher card](vidore-card.md) assigns CC-BY-4.0 to generated annotations, qrels and metadata. Source PDFs and OCR markdown inherit their original publishers' terms; the dataset-level tag is not a blanket source-document licence.

The current Dataset Viewer returned 52 document-metadata rows (50 slide decks and two books), with publisher page counts totaling 2,313. The connector does not support pinning its row view. Both pinned revision `262e203d7c59c55947f7042812e0bcc1eee190b1` and observed main `3abd4aa8a9445fb5538a78a19ba50bd57bd22b5c` expose the same metadata-file Git object `25caf449b374ed3090e000135ca7b69c387260fe`. The pinned 11,689-byte parquet was directly fetched and its SHA256 measured as `9023805acea8dafe0efb02615107b4902cf4f111f7706b6844395c9338c15a8e`; native decoding was not performed, and that raw copy was lost in the executor reset.

Two book entries were then read individually from the viewer so their complete licence cells could be inspected:

| Row | Source file | Publisher source | Publisher page count |
| --- | --- | --- | ---: |
| 15 | `drug_resistance_book.pdf` | [Ethics and Drug Resistance](https://link.springer.com/book/10.1007/978-3-030-27874-8) | 452 |
| 28 | `medicine_vaccine_book.pdf` | [Access to Medicines and Vaccines](https://link.springer.com/book/10.1007/978-3-030-83114-1) | 373 |

Both cells repeat an FDA website public-domain statement despite pointing to Springer. Preserve this original metadata discrepancy; do not relabel the books as FDA works.

Primary publisher evidence resolves the general book licence:

- [Ethics and Drug Resistance front matter](https://link.springer.com/content/pdf/bfm:978-3-030-27874-8/1), PDF page 4, declares CC-BY-4.0.
- [Access to Medicines and Vaccines front matter](https://link.springer.com/content/pdf/bfm:978-3-030-83114-1/1), PDF page 3, declares CC-BY-4.0.

Both licences retain credit-line exceptions for third-party material. Attribution, source and licence links, and identification of changes remain required. These external rights observations do not prove that the dataset copies match the publisher editions or that every selected figure has cleared rights. Exact payload verification and page-level credit checks remain necessary before use.

The [FDA website policy](https://www.fda.gov/about-fda/about-website/website-policies) is relevant to genuine FDA source material and retains exceptions for content otherwise noted. Fifty FDA-domain metadata URLs alone do not certify each slide's third-party content. No broad rights exception, new distribution decision, private record, clinical label or model qualification is claimed.

Keep all pages, crops, OCR derivatives and translated-query variants in their parent-document/query families. The card's OCR markdown is a derivative, not gold transcription; merged answers have an LLM-construction step. No retrieval model has been compared in this increment.
