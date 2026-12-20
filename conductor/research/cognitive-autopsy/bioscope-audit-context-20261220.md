# Public BioScope training ingestion audit — 20 December 2026

The existing component register identifies this public mirror but does not admit the collection. The existing MedEinst adapter is dataset-specific and cannot read the selected Parquet schema. This increment uses an exact temporary maintained PyArrow reader for a lossless JSONL materialization, then existing JSON-shape helpers and standard-library audits. No runner, framework or repository dependency changes are justified.

Scope is only `abstracts/train.parquet` at Hugging Face `tasksource/bioscope-spans` revision `042825641b80ee236d1df7be6e260cbbf573b875`. The selected payload is 1,644,103 bytes, SHA256 `61053eb8d516d21ce249cb6dc636a74ee87c9571c0677e72c2fb9362ae386ef2`; its LFS pointer Git OID is a different identity. Raw payloads and derived JSONL stay outside this public repository. Clinical CMC, full-paper and heldout payloads are excluded.

The primary BioScope page permits research use and separately describes clinical licensing. The exact mirror card declares CC-BY-2.0, preserves original article terms and excludes masked clinical data. This supports the narrow local research ingestion audit, not a blanket redistribution or clinical-use conclusion. Attribution remains to Vincze et al., BMC Bioinformatics 2008, DOI 10.1186/1471-2105-9-S11-S9, and Sileo 2024 tasksource.

The audit will preserve complete row and span denominators, character-offset checks, duplicate IDs, sentence-group consistency, scope/cue linkage and explicitly declared document tokens. It will not turn a sentence group or token prefix into independently verified source-document identity. Original train-only linkage, cross-split independence and qualified task/reference mappings remain separate.

Tests precede the audit script; the retained initial execution fails because that module does not exist. These tests use synthetic strings and identifiers only.
