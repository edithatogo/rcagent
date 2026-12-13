# Invented document-to-timeline pilot inputs

Six one-page PDFs and their fixed PNG renderings contain invented incident
clauses with synthetic staff placeholders. All six share one authored style
family. They are visible development examples, with no clinical records or
independently sampled test population.

The literal [reference](reference.json) was authored before the producer and
model execution. It specifies 23 known and seven unknown targets across actor,
assertion, event time, recording time and recipient availability time. These are
textual labels; a planned or negated clause does not establish an occurrence,
and availability does not establish reading or an entitlement to access.

| Page | Deliberate challenge |
| --- | --- |
| Affirmed clocks | Three distinct clock roles in a wrapped paragraph |
| Negated event | Negation and two absent clock roles |
| Recording only | Recording and availability must not substitute for absent event time |
| Uncertain clock | Uncertain assertion and two unresolved event-time alternatives |
| Unicode planned | Accented actor/action text and a planned assertion |
| Two column | The intended clause continues down the left column, then down the right |

[authoring.json](authoring.json) records each PDF and PNG byte identity and the
rendering runtime. The PDF generator uses a 512 by 512 canvas, Helvetica with
WinAnsiEncoding and explicit drawing positions. PDFium renders a full, unrotated
page at scale two into 1024 by 1024 PNGs. Rendering these authored files is not an
independent validation of renderer accuracy.

The original drawing generator and a source-authoring API failure are retained
in the [experiment bundle](../../../evaluation/results/document-timeline-pilot-20261213/).
The failure occurred before any extraction or model invocation. The corrected
generator completed all six PDFs and renderings before the input freeze.

Producers receive the selected PDF or PNG, never this reference. The predeclared
downstream paragraph view collapses whitespace only; raw output, fresh text
hashes and UTF-8 spans remain separate. No clock, punctuation, Unicode or column
order repair is allowed after observing the outputs.
