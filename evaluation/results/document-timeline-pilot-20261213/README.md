# Paired document and timeline pilot, 13 December 2026

Native PDF extraction and Granite Docling v2 500M both preserved the six invented
paragraphs exactly after the predeclared whitespace-only reconstruction. Each
recovered all **23 known timeline slots** and abstained on all **seven unknown
slots**. No ingestion-induced loss was observed on this visible development
fixture. There is no observed accuracy gap here that justifies running the 2B,
Vision or visual-retrieval challengers.

This is six pages from **one authored style family**, with one attempt per page
and method. The pages are short and legible, with fixed fonts and no scans,
handwriting or tables. These results do not qualify general document extraction,
clinical timelines, consumer laptops or GitHub Actions performance.

## Inputs and experiment order

The [literal reference and source files](../../../tests/fixtures/document-timeline-pilot/)
cover three distinct clock roles, negation, a missing event clock, conflicting
event-time alternatives, Unicode text, a planned assertion and a two-column
layout. A known timestamp on a planned or negated assertion remains an attribute
of that assertion; it is not evidence that an event occurred.

The reference SHA256 is
`c3c184452494afbfd4d89d18b9a35ef1440776b902dbe254e4d1fc925e2c1cfa`.
All six PDF/PNG pairs and the literal labels were authored before extraction or
model invocation. The original source-authoring script used an unsupported
PDFium page context manager and failed after writing one PDF, before rendering
any image. [The initial script, PDF and failure](initial-authoring-attempt/)
are retained. The corrected generator produced all six source pairs before the
experiment freeze.

Independent pre-execution review required the downstream evaluator and consumed
provenance/parsing helpers to be frozen alongside the producer. The earlier
unexecuted plan is preserved under [pre-evaluator-plan](pre-evaluator-plan/), with
its fingerprint and amendment reason in [protocol.json](protocol.json).
The revised [run plan](run-plan.json), evaluator and all 45 bound artifacts were
committed locally at `1720b9912b3a114c8f071d0b6c6674a3d316e70f` before execution.
Its separately held fingerprint is
`sha256:0c422da344ba2eb685e2c8a16b0e7b6c63119fa5c90859e7c8399616756e71ac`.

The twelve source attempts ran once in an exclusive `tools.document_run` ledger:
six native PDF extractions and six model invocations. Every attempt completed and
has raw output, a producer receipt, a start record and a captured process result.
Every model invocation ended with EOS; none reached the token budget. The raw
outputs were retained before a separate six-attempt postprocessing plan was
frozen locally at `0596d523d28ad0d2388a96375ca6cd9f4923cebf`. Its fingerprint is
`sha256:2c461a4f1b39675b975683a1f331eabf14abff31d6e94754f9dc99affa36b060`.
All six postprocessing attempts completed without XML repair or inference reruns.
Integration records the published/receiving relationship of these local commits
separately.

## Exact model, runtime and device

| Component | Executed configuration |
| --- | --- |
| Model | `ibm-granite/granite-docling-v2-500m` |
| Immutable revision | `54ee27705cf09546fe711a6641a30fc65db52bf9` |
| Weight payload | 1,153,217,716 bytes; SHA256 `eb24074394103f012c7286c221bcc44bd90724b1d0ee7a592efb205cdeac8338` |
| All seven admitted model/processor files | 1,166,725,039 bytes, independently downloaded and locally verified |
| Inference runtime | Python 3.12.16, Transformers 5.23.0, torch 2.14.1+cpu |
| Execution | CPU FP32, eager attention, four intra-op threads, one inter-op thread, seed zero |
| Generation | Fixed `<doclang>` prompt, greedy, one beam, maximum 512 new tokens |
| Input transform | Full 1024×1024 PNG to one 512×512 tile; forced coarse route; no crop, rotation or padding |
| Native runtime | Python 3.15.2, pypdfium2 5.13.0, PDFium 153.0.7999.0 |
| Postprocessor | Separate Python 3.12.16 environment, docling-core 2.109.0 and doclang 0.10.1 |
| Device observation | Linux x86_64 container; nine logical/affinity CPUs; reported AMD EPYC 9V45; about 9.7 GiB total memory |

[Setup receipts](setup/) preserve installed distribution versions and verified
wheel RECORD hashes, artifact acquisition, installation logs and the actual
device observation. The experiment reused the prior [inference lock](../granite-docling-500m-20261202/requirements.lock)
and [postprocessing lock](../granite-docling-500m-20261202/requirements-post.lock).
No remote model code, GPU, quantisation, external inference or paid compute was
used. Producer processes apply the previously reviewed kernel socket restrictions
and explicit offline/telemetry settings before loading the native runtime.

## Measured results

[evaluation.json](observed/evaluation.json) was produced by the unchanged frozen
evaluator. Its SHA256 is
`76d5679509431fa6be8178acb1b6b482c8e95dfb7ed0555e2936e6a50b7cf4f4`.

| Measure | Original authored text | Native PDFium | Docling 500M |
| --- | ---: | ---: | ---: |
| Eligible pages | 6 | 6 | 6 |
| Exact reconstructed paragraphs | 6 | 6 | 6 |
| Character edits across 621 reference characters | 0 | 0 | 0 |
| Known slots recovered | 23 / 23 | 23 / 23 | 23 / 23 |
| Unknown slots answered | 0 / 7 | 0 / 7 | 0 / 7 |
| Known-slot loss from original text | 0 | 0 | 0 |

The model generated 42–109 tokens per page. Generation took **4.147–10.441
seconds**, and wall time inside the producer was **9.632–17.651 seconds**.
The largest process peak RSS was **3,851,603,968 bytes**, about **3.59 GiB**.
Native extraction took **0.021–0.035 seconds** inside the producer and its largest
process peak RSS was **35,889,152 bytes**, about **34.23 MiB**.

[execution-summary.json](observed/execution-summary.json) records every attempt's
wall time, CPU time and peak RSS; complete individual measurements remain in
[the producer receipts](observed/outputs/). These are single observations on
different page lengths, not repeated-trial latency distributions or performance
budgets. The timer excludes the outer batch's integrity hashing and interpreter
imports that precede the timer. Model/page verification warms the OS file cache.
The 120-second process timeout and sampled 5 GiB RSS/1 GiB free-memory watchdog
are declared bounds, not hard memory or descendant containment guarantees.

## Source and derivative integrity

Native output is checked against its exact PDF input and output descriptor.
Model evaluation verifies the PNG input, pinned model revision, completed EOS,
raw DocLang hash, postprocessor input hash and exported document hash. The
existing strict `project_doclang_page` seam follows positional body references,
projects the full-page grid and constructs fresh UTF-8 text spans. Unsupported
groups, tables, pictures, nested structures or multiple pages would remain
failed cases in the unchanged denominator.

Each original/native/model paragraph has its own byte hash. The sole downstream
text transformation is `" ".join(raw.split())`: whitespace collapses, while
characters, punctuation, Unicode, dates and column order are not repaired.
`link_narrative` receives only this source view, then supplies source-bound actor,
assertion and clock witnesses through the existing D0/D2 contracts. Expected
labels are read separately by the evaluator. Seven unknown slots remain unknown;
abstention on them is not counted as recovered known information.

Structural and byte checks do not establish document truth, glyph alignment,
independent reading-order correctness, recipient awareness or clinical meaning.
The two-column example follows the author's declared left-column-then-right-
column order. Both actual producers preserved it in this particular document.

## Reproduction and remaining scope

The historical plans intentionally contain exact original paths, binary and
source identities. Reproduction requires unused output directories and a new
reviewed plan identity; never overwrite or resume the retained attempts. The
sequence is source/runtime acquisition, preparation and review of a new plan,
`execute_plan.py`, a separately reviewed postprocessing plan, then `evaluate.py`.
The model producer reads images and local runtime files, never reference labels.

The recorded evaluation can be replayed without loading a model by supplying a
work directory whose `outputs/` contains the unchanged archived producer files:

```sh
uv run --no-sync python evaluation/results/document-timeline-pilot-20261213/evaluate.py \
  --work evaluation/results/document-timeline-pilot-20261213/observed \
  --output /tmp/document-timeline-pilot-replay.json
```

Use a new output filename because the evaluator writes exclusively. Such a replay
checks retained observations; it is not a fresh model or PDF extraction run.

Broader document families, scanning/photograph degradation, tables, small print,
general coordinate transforms, labelled clinical timelines, calibrated models
and actual target-device/Actions measurements remain separate qualification
work. Larger or specialised models should be tested against an observed residual
error on those admitted tasks. This successful small fixture supplies no such
residual and no reason to promote a model as clinically qualified.

## Primary sources

- [Immutable publisher model card](https://huggingface.co/ibm-granite/granite-docling-v2-500m/blob/54ee27705cf09546fe711a6641a30fc65db52bf9/README.md)
- [Pinned native Transformers implementation](https://github.com/huggingface/transformers/tree/v5.23.0/src/transformers/models/granite_docling)
- [Pinned upstream DocLang deserializer](https://github.com/docling-project/docling-core/blob/v2.109.0/docling_core/transforms/deserializer/doclang.py)
- [pypdfium2 5.13.0](https://pypi.org/project/pypdfium2/5.13.0/)
