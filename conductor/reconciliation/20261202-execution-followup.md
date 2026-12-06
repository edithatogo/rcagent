# Synthetic execution follow-up — 2 December 2026

Date basis: Australia/Brisbane. Starting received branch: `master` at
`341b35780e42bfa109346b0164b3c643bc86b42b`. This record continues Tracks 19 and 20;
it does not replace their [first receiving receipt](./20261202-document-timeline.md).

## Scope and ownership

The user authorised continuation, implementation, normal checked merges and
pruning. The current increment uses invented sources, an actual native-PDF
extractor, the existing deterministic timeline parser, and a bounded attempt to
run the exact pinned Granite Docling v2 500M on a shared invented page. Model
download and CPU feasibility execution are part of this new increment; the prior
metadata-only and model-free observations retain their original meanings.

Track 12 retains scientific and dataset ownership, Track 13 canonical assurance,
Track 14 policy applicability, and Tracks 19/20 their delivery scope. Separate
CTG, spirometry, CXR, blood-gas and observation-chart lanes retain their owners. No clinical records,
external model service, paid compute, deployment or clinical decision is part of
this increment. Existing policy-watch automation is retained.

## Frozen development inputs

- The timeline reference manifest declares 14 scored cases, 13 authored grouping
  IDs, 44 known and 40 unknown slots per arm, plus three excluded partition
  sentinels. Its externally held fingerprint is
  `sha256:4e218f1f98e604f95eb732b5e3739fa50646c455a3b6e9f84f29db5818d56b3f`.
  The existing parser grammar was visible before these labels; this is software
  development evidence, not a blinded generalisation study. Grouping IDs do not
  demonstrate independent case families.
- The native document contains two pages in one invented document family. Its
  SHA256 is `4d381ec0ae31384e59babbac570ed31c68e34f24964e863b7ce50efb2178d00e`.
  Literal text, coarse containment regions and order were frozen before the new
  producer. The reference-file SHA256 is
  `dcae7c9c0a8b19f22d90a7f238d925e07255cfabbfa73639e5a5d29c3ab6f3e9`.
- The model attempt uses the unchanged 512 by 384 pixel first-page image,
  SHA256 `c6779fed65abb397ae95fcd12a8b073dda178f60f58351a94f9662295fc0f05a`.
  Native rendering and model preprocessing have separate transformation records.

Input and reference commits precede the new producer locally. The published commit
mapping preserves their content and ordering, with every published tree matching
its reviewed local tree. Separate agent authorship is
recorded with correlated-agent and visible-development limitations; it is not
independent human or clinical adjudication.

## Executed results

| Component | Actual observation | Scope |
| --- | --- | --- |
| Existing narrative parser through the new execution bridge | 28 complete case/arm attempts; rules answered 39 of 44 known slots correctly; 40 unknown slots with zero overclaims | 14 authored cases; 11 completed, two abstained and one actual parser-budget failure; abstention control answered zero known slots |
| Native PDF extraction | Two of two page texts, four of four uniquely matched regions and coarse containment checks, and both reading orders matched | One invented document, two pages; pypdfium2 5.13.0 / PDFium 153.0.7999.0 / Pillow 13.0.0 |
| Granite Docling v2 500M | One completed CPU generation, 28 output tokens, normal EOS, 4.200808 seconds generation time; process wall time 11.433340 seconds, rusage peak RSS 3,827,593,216 bytes | One shared invented page; FP32/eager, four CPU threads, forced coarse one-tile route; no MTP execution |
| Upstream DocLang deserialization | Exactly two text items matched the first page's literal reference and order; no XML repair | Separate docling-core 2.109.0 / doclang 0.10.1 environment; no inference rerun |

The [timeline execution receipt](../../evaluation/results/timeline-execution-20261202/author-execution.json)
contains actual parser traces, predictions, scorer output and code/runtime hashes.
Five known slots remain unanswered: three in unsupported wording, one ordering
question in a multi-event source, and one in the source exceeding the parser's
16-line limit. None is removed from the denominator. Event-category classifiers
from earlier work are not substituted for temporal-field extraction.

The [native experiment receipt](../../evaluation/results/native-document-20261202/experiment.json)
records actual invocation separately from the pure evaluator. The latter checks
supplied observations and leaves execution/rendering authentication false. Native
regions become fresh UTF-8 derivative spans, including the multibyte `Café`;
original PDF, page images, observations and derived text retain distinct hashes.

The [model evidence bundle](../../evaluation/results/granite-docling-500m-20261202/README.md)
binds seven locally verified public artifacts, the hashed inference package lock,
reviewed native implementation, original image, preprocessing and budgets before
model loading. The 1,153,217,716-byte safetensors payload matches publisher SHA256
`eb24074394103f012c7286c221bcc44bd90724b1d0ee7a592efb205cdeac8338`.
The complete inference stack uses Python 3.12.16, torch 2.14.1+cpu,
torchvision 0.29.1+cpu and Transformers 5.23.0. Network socket creation/connects
were denied in the child by a tested seccomp filter; model custom remote code was
disabled. Input/reference/model hashes and actual output are retained.

The only paired native/model denominator is **one page from one authored
document**. Native extraction also covers its second page. These observations do
not establish population accuracy or rank models. The model internally resized
the 512 by 384 image into a 512 by 512 tile. The upstream deserializer reports a
512 by 512 frame; those coordinates have not been admitted as source-pixel boxes.
No document-derived timeline-loss or clinical result was measured.

### Model execution limits retained after review

The 180-second and 5-GiB settings were supervisor thresholds sampled every
0.2 seconds, not hard cgroup memory limits. The observed one attempt matches the
preregistered intent, but historical output paths are overwritable and do not
enforce an append-only attempt ledger. Package/source hashes are snapshots, not
authenticated proof of loaded code. Integrity verification warmed the file cache
before the process started. The measured CPU container is neither a consumer
laptop nor a GitHub Actions model run. Repeated-run variance, latency percentiles,
quantisation, difficult documents and source-pixel alignment remain unqualified.

The preserved scripts are historical experiment evidence, not a supported
production runner. They retain original paths and exact executed bytes. A reusable
runner needs new immutable attempt/output handling and its own tested interface;
do not silently edit or reuse an old receipt as evidence of a new execution.

## Review and validation

Independent agent reviews found no blocking defect in the new timeline and native
document components. The document author reviewed timeline source, references and
tests and independently ran its 28 tests. The timeline author separately reviewed
native source, fixtures and receipt, reproduced the pure evaluation, and checked
page reordering, decomposed Unicode and image-witness rebinding. That reviewer
also rehashed the frozen model artifacts/scripts and inspected the actual completed
run. Root integration review covered both components and the scope disclosures.
These are correlated agent engineering reviews, not independent human or clinical
adjudication. Source identities are recorded in the machine-readable checkpoint.

The integrated full local validation at `dde3fe48a5ce83073cc4d6b65524f7842b9fcd57`
passed Ruff, formatting, ty, basedpyright with zero diagnostics/debt, Bandit,
Vulture, governance validation and all seven deterministic regression cases.
Bandit retained warnings from unchanged suppression comments; this increment
adds no suppression or allowance. Pytest finished with **4,120 passed, 52 failed
and 12 skipped**, and 93.85% branch coverage. The same existing socket/process
tests fail because this host denies AF_UNIX socket creation. The optional native
runtime test is skipped in the locked environment; the real producer was exercised
separately with the recorded optional runtime. Supported hosted socket/process
tests and all matrix/coverage/mutation gates remain enabled.

### Final hosted acceptance and receiving

[PR #235](https://github.com/edithatogo/rcagent/pull/235) received source
`5d5beaeb4d30a2db96350ac20dd4e71c84a7a081` through normal merge
`745cae447512b3121cbe7c66b181d6f03ac19b75` at 23:36:38 UTC on 1 December 2026
(2 December in Australia/Brisbane). The receiving tree is exactly the reviewed
tree `5d41e6a5830a9566e292fb4811085dab70602ced`. No gate was bypassed.

The [final-source Quality run](https://github.com/edithatogo/rcagent/actions/runs/46770075520)
passed all nine jobs, including official conformance, the complete platform
matrix, four-database combined coverage, mutation and the synthetic profile.

| Hosted environment | Passed | Skipped | Coverage with branches enabled |
| --- | ---: | ---: | --- |
| Linux / Python 3.11 | 4,242 | 1 | 95.03% |
| Linux / Python 3.15.2 | 4,242 | 1 | 95.03% |
| macOS | 4,242 | 1 | 95.05% |
| Windows | 3,981 | 262 | 90% rounded in its report; retained in the combined gate |

The single non-Windows skip is the optional actual PDFium integration. The final
Codecov patch gate passed at **95.71%**, above its unchanged 90% target. All four
required branch databases validated and combined above the 90% floor. Mutation
recorded 24 of 24 real kills without excluded verdicts; the profile completed
300 synthetic schema/provenance round-trips. The profile is not a model or
target-device performance measurement.

Applicable privacy, dependency, Mermaid and CodeQL checks passed. Blocking
OpenGrep scanned 89 Python files with zero findings and zero analysis errors.
The supplemental Qodana scan retained three advisories in that scope; the
all-tracked-source scan retained **176 advisories across 309 files**, with zero
analysis errors. Those advisory totals have not been individually classified as
new or pre-existing; a successful scan is not their clearance. Semantic detection
coverage and historical registry parity remain unestablished/unavailable in the
scanner receipts. The two optional offline-AI jobs were still queued and are
not executed scans.

Issues #226, #227, #3 and #125 received appended execution/acceptance evidence.
Their preceding bodies and open states were read back and preserved; native
parent links and other owners' work were not changed. DE03 and TC04 remain partial.

The source feature branch was automatically deleted after merge. Four clean
implementation/test worktrees and their branches were removed after checking
their owned paths against the received source; the local integration branch was
also removed. Other delivery owners and retained qualification branches were
preserved. The older merged `codex/typing-native-conformance-20261113` branch
remains under the previously recorded connector deletion limitation. Subsequent
receiving-master [Quality](https://github.com/edithatogo/rcagent/actions/runs/46771413906),
[official conformance](https://github.com/edithatogo/rcagent/actions/runs/46771413894)
and the other applicable privacy, diagram and security workflows also passed on
`745cae447512b3121cbe7c66b181d6f03ac19b75`. Optional offline-AI remained queued;
the separate post-merge observation is retained in the JSON checkpoint.

### Automated review follow-up

PR #235 review found that the separate replay helper omitted `source-review`,
which the frozen downloader needs for its metadata file. The helper now creates
that directory. A regression first failed at the downloader's actual file write
and then passed after the repair. It uses a fresh directory and real setup,
log, receipt and metadata writes; installation subprocesses and HTTP transport
are mocked. The targeted regression does not establish an end-to-end model replay.
The helper, test and amended bundle checksums have separate identities in the
JSON checkpoint. All original frozen scripts, manifests, outputs and receipts
remain unchanged. The recorded handoff ZIP hash identifies the original bundle,
before this non-frozen helper amendment.

The reported string-subclass fingerprint bypass was rejected by the public API's
existing recursive exact-built-in admission. The existing regression passed.
Three additional cases overriding both equality methods rejected before either
override ran, including a recomputed ordinary freeze and an overridden external
fingerprint. No production change was warranted by that finding.

The historical model script has a zero-duration edge in throughput calculation:
it would preserve raw output, record failure and exit nonzero. Its actual
4.200807983999766-second duration and 28-token output reproduce the recorded
6.665384399060302 tokens/second exactly. The executed bytes remain frozen. A
separately versioned runner must retain generation outcomes and report throughput
as unavailable, with an explicit reason, for nonpositive or nonfinite timing;
an epsilon-derived rate is not acceptable evidence.

### Native runtime contract coverage

The replay-fix head passed Quality but failed the configured Codecov patch gate
at 78.85%, against a 90% target. It remained unmerged. Most missing producer
lines had only been exercised in the separate optional-runtime experiment;
portable upstream-response rejection and cleanup tests were missing.

A test-only follow-up adds 58 public-API contract cases using an explicitly fake
backend. They cover native frame/count/type admission, unaltered observation
capture, output bounds, empty extraction, and exact error/resource ownership
across ten failure stages. The doubles deliberately return unrelated text and
non-PNG bytes; their outputs are not actual extraction or rendering evidence.

The combined native/runtime/timeline/replay run passed 127 tests with one optional
real-runtime skip. Coverage.py's combined statement/branch readout was 96.77%
for both changed modules: native 97.00% and timeline 96.34%. Every native producer
line was exercised. An independent reviewer reproduced 98 passing native tests,
the optional skip and 97.00% coverage. Strict active-scope and repository gates
passed. No production source, existing test, frozen fixture, experiment, runtime
dependency, CI configuration, exclusion or coverage threshold changed. The final
hosted patch result subsequently passed at 95.71%, as recorded above.

## Reconciled next work

DE03 and TC04 remain partial. The next document work is a reviewed DocLang-frame
conversion, broader frozen challenge cases, and repeated measurements on actual
target devices. A reusable bounded runner must enforce immutable attempts before
optional Actions studies. Larger Docling, Vision and embedding candidates retain
their selected roles and exact pins; none is promoted by this 500M observation.

The next timeline work requires temporal labels and selected family splits, then
learned temporal/encoder/local arms and matched frontier substitution. HDC ethics
approval remains recorded; the selected HDC edition and annotation bundle are
still unverified. Existing metadata candidates, MIMIC access/label limitations and
dataset rights records remain unchanged. No restricted or real-case payload was
processed. Calibration, critical-error analysis and adaptation value still need
the planned empirical data. The existing policy source/watch lane continues with
its existing owner and schedule.

The existing policy watch was observed enabled for Monday 08:00 in
Australia/Brisbane, with the next scheduled check on 7 December 2026. No duplicate
schedule was created and no successful search was inferred from that configuration.
SearchRight use remains conditional on an admitted live provider; fallback searches
must retain their actual provider identity and issuer/version evidence.
