# CM01 readability and prose revision

The same Pandoc-AST prose extraction was applied before and after editing. Headings, metadata, tables, lists, code, mathematical markup, references, declarations, URLs and numeric citation markers were excluded. Scores therefore describe the selected prose, not total manuscript length. Textstat 0.7.13 used en_GB and the hash-pinned CMU pronunciation dictionary.

| Scope / measure | Before | After |
| --- | ---: | ---: |
| Abstract: Words | 389 | 298 |
| Abstract: Sentences | 28 | 23 |
| Abstract: Flesch Reading Ease | 5.92 | 26.76 |
| Abstract: Flesch–Kincaid grade | 15.89 | 12.75 |
| Abstract: Gunning Fog | 20.47 | 15.92 |
| Abstract: SMOG | Omitted: fewer than 30 sentences | Omitted: fewer than 30 sentences |
| Body: Words | 5251 | 3860 |
| Body: Sentences | 372 | 302 |
| Body: Flesch Reading Ease | 19.33 | 24.38 |
| Body: Flesch–Kincaid grade | 14.07 | 13.03 |
| Body: Gunning Fog | 17.64 | 16.29 |
| Body: SMOG | 15.09 | 14.17 |

Higher Reading Ease and lower grade/Fog values indicate simpler sentence/word structure under these formulas. US-grade labels are approximate even when Australian-English spelling is retained. Technical nomenclature, source distinctions, denominators and negative findings were preserved. No readability threshold was used to accept scientific conclusions.

## Separate repository-standard PDF checks

The unchanged selected repository-standards audit_readability.py was also executed on each final canonical review PDF, with its own en_US setting and whole-PDF extraction. Its results include references, tables, source identifiers and repeated page furniture, so they are not pooled with the prose-only before/after comparison. Both JSON outputs repeated byte-for-byte.

- CM01_Manuscript_2027-01-02.pdf: 5,645 extracted words; 417 sentences; Reading Ease 19.19; Flesch–Kincaid 13.95; Gunning Fog 16.91; SMOG 14.67.
- CM01_Supplement_2027-01-02.pdf: 5,811 extracted words; 395 sentences; Reading Ease 16.09; Flesch–Kincaid 14.67; Gunning Fog 17.37; SMOG 15.12.

The original manuscript remains available at the baseline commit. The final source hashes, cleaned text, runtime versions, package pins, dictionary receipt and all executed command results are retained in the publication-quality package.
