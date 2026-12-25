# Optional public CPU document modality qualification

Status: prepared and tested orchestration; **hosted model runtime unqualified until an actual retained Actions run is reviewed**. This directory adds no parser, model implementation, dependency-resolution framework or alternate inference route. It composes the retained `granite-docling-500m-20261202` setup/download helpers, `document-timeline-pilot-20261213/produce.py`, `tools.document_run`, profile 1.1 projection and the unchanged document-information-loss comparison.

## Fixed question and denominator

The model receives the dataset agent's four authored 1024-square page PNGs, twice each, with the original fixed 512-square coarse tile, `<doclang>` prompt, greedy 512-token budget, CPU float32, four compute threads, one interop thread and seed zero. The PDF originals, PNGs, authoring recipe and literal reference bytes remain separate, SHA256-bound inputs. The 34 source/data/runtime pins in `protocol.json` are frozen before execution.

There are eight planned inference slots and eight planned strict-post slots. A missing or altered inference output cannot produce a valid post input: that post slot remains explicitly not invoked. A bound truncated or non-EOS raw output is still offered to the unchanged strict post producer and its rejection is retained. No input is repaired, normalized, regenerated or substituted. The projection accepts only profile 1.1's existing bounded schema; table/rich-layout rejections remain results.

Every model slot receives `compare_document_text(compare_chronology=True)` against exactly the same raw reference view used by the native-PDF/Tesseract baseline. Missing, failed, truncated and unsupported outputs keep their full reference denominators. Raw model output is not substituted for valid projected text. Dates, clocks, quantities, units, polarity, attribution, D1 observations/contexts and D2 pair outcomes remain separate. A completed projection beyond the existing character-distance helper's 4096-character budget keeps its downstream comparison; only that optional fidelity metric becomes unavailable.

Raw files can survive a failed, timed-out or output-limited child. Scoring therefore reconstructs each matched inference and post capture with the existing `inspect_document_run` and its retained plan fingerprint. Completed credit requires both captures to be successful, in addition to complete producer metadata and bound output bytes. Failed or unknown captures retain their files and full downstream denominators. Native post rejection and projection rejection remain distinguishable in the case receipts.

The retained baseline is indexed by Git blob `853d1bb9a6dd5156a71ea915d62cbd348b58d399`. Its 16 native/OCR attempts are separate executions. They are not rerun here, and their local timings are not pooled with a hosted model's timings. One authored content/style family supplies all four variants; three prose PNGs are byte-identical. The model therefore sees two unique page images across eight planned attempts. Repetitions and document packaging variants are not independent samples or held-out evidence. This experiment does not admit natural handwriting or a natural scanned-page population.

## Optional public trigger

The workflow is `.github/workflows/document-modalities-docling.yml`. It responds only to adding `document-modality-cpu-qualification` to PR 294 in public `edithatogo/rcagent`, with a same-repository, nonfork head on `codex/document-evidence-qualification-20261220`. It also requires `github.run_attempt == '1'`. Ordinary PR synchronization and GitHub's rerun control do not start these model calls. Reapplying the label would be a new explicit trigger and must not be used to search for a better result.

The workflow has read-only contents permission, checks out the event's exact head SHA, disables persisted checkout credentials, uses no repository secrets and uses the standard `ubuntu-24.04` runner. The dedicated label may need repository-side creation; a generic evaluation/runtime label must not silently become an inference trigger. There is no `pull_request_target`, paid runner, HF Job, automatic retry or release/integration step.

GitHub's primary documentation explains that a `pull_request` workflow is loaded from the PR merge commit, so this new workflow can run before the implementation is merged. It also lists `labeled` as a supported activity. The workspace checkout is explicitly the PR head, and receipts retain both head and workflow/merge identities. A missing label, merge conflict, disabled Actions policy or queued runner remains an execution limitation rather than a reason to change permissions or merge this PR.

Sources checked during preparation:

- [GitHub pull-request workflow source](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)
- [Supported pull-request activity types](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
- [GitHub context availability](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts)
- [Standard public runner specifications and free public usage](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)

The last source lists the standard public `ubuntu-24.04` label as four CPU cores, 16 GB RAM and 14 GB SSD. Those advertised capacities are planning information. Actual CPU, memory, image version, free space, Python binary identity and installed distribution receipts must come from the run.

## Existing setup and runtime controls

The legacy `setup_env.main()` is deliberately not invoked because it recompiles `requirements.in` and overwrites `requirements.lock`. This is a retained portability rejection, not a reason to modify a historical lock. The composition calls the same helper's `run()` for the original venv/install/freeze stages with the unchanged model and post locks, 30/420/30-second stage caps and its 4 GiB free-space reserve. It invokes the original downloader with the exact seven-file allowlist, revision, publisher hashes, 1.2 GB acquisition cap, 360-second budget and 4 GiB reserve.

`inspect_runtime.py` verifies installed wheel RECORD hashes without loading a model. Its output must match the historical Python 3.12.16 and distribution name/version inventories. The exact locks, interpreter hashes, inventory payload hashes, installer binary hash, producer source hashes and acquisition receipt are retained. RECORD verification is a local consistency check, not an external execution attestation. The freshly acquired seven model files must also match every retained filename, byte count and SHA256 before the existing producer is invoked.

The `run` phase uses the post environment as the controller environment. The post lock already contains the JSON-schema dependency needed by the existing evidence helpers; no core environment or new requirements file is installed. Child interpreters are resolved, nonsymlink paths with `-S` and explicit isolated site-packages paths. The fixed child environment sets the existing offline variables. The original producer's Python socket guard, local-only model loading, CPU assertions, 5 GiB RSS watcher, 1 GiB available-memory reserve, 120-second inference budget and 30-second strict-post budget remain unchanged. These controls are not an OS sandbox or hard descendant containment.

The job uses a new run-specific directory, exclusive plans/receipts and the existing no-resume process runner. Before any acquisition it records eight inference/eight post slots. Setup failures retain their stage, logs and unattempted denominators. Artifact upload runs on failures and includes declared/outcome records, exact locks, source metadata, runtime/acquisition receipts, plans, captured streams, raw DocLang, token IDs, native exports, projections, derived text and all comparisons. It excludes virtual environments and model weights.

## Measurement interpretation

Model-load, generation, in-main producer wall, process RSS high water, outer batch elapsed and setup cost are separate fields. The existing producer wall timer begins after argument parsing and output-directory creation, so it excludes interpreter startup and top-level imports. Generated-token throughput uses only the retained generation interval. A job's green status means that the planned evidence collection completed; it does not establish accurate extraction.

The producer's historical `consumer_laptop_or_actions_measurement=false` field remains unchanged. The outer workflow receipts separately identify whether an actual hosted run occurred. Neither that outer context nor byte hashing establishes clinical accuracy, source-pixel alignment, model training independence or complete runtime isolation. Table topology and quantized coordinates remain distinct; unavailable cell geometry stays unavailable. No laptop configuration is qualified by this workflow.

## Engineering verification

The initial 12 focused tests failed against explicit unimplemented seams before implementation. The completed local suite covers exact input drift, fixed matched attempts, missing and altered post inputs, truncation, bound positive projection, reference denominators, strict-post/projection rejection, runtime/model identities, setup failure, no-overwrite execution, all-slot scoring, CLI routing and the workflow's opt-in/failure-artifact controls.

The process-runner integration test invokes eight tiny, declared unit-only Python children; it performs no model inference. Setup and successful model/export fixtures in unit tests are explicitly mocked controls, not qualification outcomes. A separate import-only check reused the previously installed pinned native post runtime and confirmed that all three controller helper modules import there; it did not install anything or execute a model. Exact RED/GREEN, coverage and static-check results are recorded in `test-receipt.json`. Independent workflow review is required before the parent publishes/enables the trigger.

`test-receipt.json` and `artifact-index.json` preserve the pre-review snapshot. Independent review then demonstrated that complete-looking files could be credited after an unsuccessful process capture. Its unchanged three-case probe uses real bounded process ledgers and only trivial exit-code children. The correction and final validation are recorded separately in `test-receipt-review-fixes.json` and `artifact-index-reviewed.json`; the superseded source/test bytes remain under `pre-review/`. These are engineering-control results, not model results.
