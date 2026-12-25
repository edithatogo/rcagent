# Raw document-text loss replay — 20 December 2026

The new evaluator completed **all twelve planned comparisons** of the six retained
13 December pages: original text versus native PDFium text and original text
versus Docling projection text. This replay exposes a downstream input-contract
limitation. It does not establish perfect retention or a new extraction result.

## What was measured

This is a post-hoc replay of **six visible pages from one authored style family**.
There were zero new samples, document extractions, model calls or clinical
records. The source PDF/PNG files, native output, raw DocLang, exported documents,
producer receipts and historical source identities remain unchanged.

[plan.json](plan.json) froze 78 input/source artifacts and all twelve pair
identities before scoring. Its SHA256 is
`f7b0ac94112342b67e7a5d851dbd1e5764d712c1c9e97ef7d8d5a11c3af73295`;
immutable Git blob `aebf4aa4dda8626303efc41b4435e469bccb534f` was created before the
run. The new loss evaluator is blob
`3ced03637de9e5fdf7f7da1e77e68341f03f31b5` from source commit
`b620cdd787d1fcc155adaadb77152440faa2178f`. All 78 frozen identities were verified
again after execution.

Reference bytes are the unchanged UTF-8 encoding of each literal reference
field. Native text bytes are read directly. Docling text comes from the retained
pilot's existing receipt-checking helper and profile 1.0 projection, using the
unchanged exported document. No whitespace, character, date or clock repair was
applied. Historical paragraph-view source IDs remain recorded separately from
the current evaluator's source IDs.

## Results and complete denominators

[observed/summary.json](observed/summary.json) and the twelve individual pair
receipts retain the full results, source witnesses, D1 observations, D2 linkage
and unsupported segments.

| Measure, per method | Native PDFium | Docling 500M |
| --- | ---: | ---: |
| Planned / retained comparison records | 6 / 6 | 6 / 6 |
| Successful comparison calls | 6 | 6 |
| Acquisition or scoring exceptions | 0 | 0 |
| Exact raw text matches to the paragraph reference | 0 / 6 | 0 / 6 |
| Supported D1 reference observations | 0 | 0 |
| Reference event pairs | 0 | 0 |
| Reference linkage event annotations | 6 | 6 |
| Derived linkage event annotations | 0 | 0 |
| Derived pages with linkage abstention | 6 / 6 | 6 / 6 |
| Derived unsupported-clause segments | 21 | 21 |

All eight D1 feature categories—date, clock, quantity value, unit, polarity,
attribution, observations and contexts—have **zero reference denominators on
every page**. Every retention fraction is null. The references use Z-suffix ISO
clocks outside the current D1 recognition contract. Quantities and units are
absent from these fixtures. Polarity and attribution in this evaluator attach to
D1 observations; with none recognised, these categories also have no denominator.
Reading-order measurements abstain for all twelve comparisons.

Each reference is a single event clause, so pairwise chronology has zero
reference pairs and a null retention fraction. The reference linkage recognises
four clauses and retains two partial clauses, with the existing missing-event-
clock and ambiguous-clock reasons. Both raw derivative methods instead produce
21 unsupported-clause segments and no event annotations. This is a measured
parser-input limitation in the unnormalised condition, not evidence of clinical
information preservation.

The [historical pilot](../document-timeline-pilot-20261213/README.md) used its
predeclared whitespace-collapse paragraph view and recovered 23 of 23 known
slots while abstaining on seven unknown slots. That result and its original
evaluator remain unchanged. This replay deliberately retains line boundaries;
it does not replace the historical text-view condition. The observed raw-input
limitation supplies no reason to run a larger extraction model.

## Resource observations

The new local replay process took 0.153549 seconds inside its recorded timer.
The twelve scoring calls totalled 0.012321 seconds; admission/projection totalled
0.006665 seconds. Peak process RSS was 44,613,632 bytes. These are one-process
scoring observations on Python 3.12.16/Linux x86_64, not extraction latency,
model throughput or laptop/free-public-runner qualification. The timer starts
after preflight identity checking and includes helper imports and result writing.

Historical native extraction, model generation and postprocessing wall/RSS
remain separately labelled in the summary and linked to their original
execution receipt. They were not measured again or combined with replay timing.

## Reproduction and validation

Four synthetic boundary tests passed after the initial missing-module RED.
They check complete twelve-pair accounting, changed-input rejection and literal
UTF-8/whitespace preservation. These are software checks, not four additional
document examples. [execution.json](execution.json) retains the observed commands,
source identities and outcomes. The original executor interruption remains in
[preparation-interruption.json](preparation-interruption.json).

A new replay requires unused plan and output paths. The driver uses the current
repository's already available core environment and runs no model:

~~~sh
cd evaluation/results/document-loss-replay-20261220
../../../.venv/bin/python -m unittest -v test_replay
../../../.venv/bin/python replay.py prepare --plan /tmp/document-loss-new-plan.json
# Retain the emitted exact plan and hold its SHA256 before scoring.
../../../.venv/bin/python replay.py run --plan /tmp/document-loss-new-plan.json --plan-sha256 <held-plan-sha256> --output-dir /tmp/document-loss-new-output
~~~

The checked-in plan and observed output are immutable historical evidence;
never overwrite or relabel them. Independent review remains separate from this
author's execution. DE03/DE04/DE06 remain partial, DE05 conditional, and clinical,
handwriting, scans, difficult layouts, new public payloads and target-device
qualification remain open.
