# Document and timeline software validation — 2 December 2026

## Scope and source identity

This receipt covers the bounded synthetic software increment for Track 19 / #226
and Track 20 / #227. It records local implementation and agent review, before
publication and hosted acceptance. The [receiving record](./20261202-document-timeline.md)
must supply subsequent exact-head Actions and native merge evidence. These are
separate gates; this receipt does not claim a merge or a successful full local run.

The integrated local source is `522107203c1e7ba3abb38efb3b211de94bb38747`, tree
`aa62b218019477566e42767e2b4b5161dd6068a9`, based on master
`eec2e8c88e421b1845e16a10e9fc1b66c964a176`. Commit identities can change when
publishing through Git data; verify the exact file hashes and tree correspondence.
No model weights, dataset payloads, private records or external inference were
used. Public model/dataset metadata and invented fixtures are the input boundary.

| Artifact | SHA-256 |
|---|---|
| `tools/document_grounding.py` | `5706b691bb8e4c30184331f5c06debd18806a035020fdbb0a46c81c8d65e884c` |
| `tests/test_document_grounding.py` | `6f7aba6f2c519e6e244f0e6644823671ac566b80523fa25f684f37376d628e53` |
| `tests/fixtures/document-grounding.json` | `3b0b76bdbfe2b42895888efe752dc09139c1962df3b6fa5f44a9c5a40a9e3515` |
| `tools/timeline_comparison.py` | `bae6d181e703d1918daa41077b56fdcabf0db2b84383e907fe350b5c19dedb1e` |
| `tests/test_timeline_comparison.py` | `4f9404aa1babaf50af8af9b80e49f57bdbff7faa5e110a2b58af2db8c0675c13` |
| `tests/fixtures/timeline-comparison.json` | `fb2c4ebfb147f6d406b38aa3b47e456c206f30deb478bb0ac07b3720af554adb` |

The comparison manifest fingerprint is
`sha256:0f7017aa2a28c6cccec414300da6e0d99b58bc9a9c9417861aff80e723d4778a`.
Its literal fixture was committed before the scorer implementation. A digest
alone does not establish a prior freeze; preserve the ordered Git history.

## Local validation

Environment: Linux x86-64, Python 3.15.2, uv 0.13.9; dependencies installed with
`uv sync --locked --extra validate --extra test --extra lint --extra assurance`.
The dependency lock and quality configuration are unchanged.

| Check | Observation |
|---|---|
| `python -m pytest tests/test_document_grounding.py tests/test_timeline_comparison.py -q` in the locked environment | 169 passed: 91 document and 78 comparison tests |
| Document author's combined document/D0/D5 run | 197 passed; document module branch-aware coverage 98.27% |
| Comparison focused run, repeated by independent reviewer | 78 passed; comparison module branch-aware coverage 99.42% |
| Ruff lint/format, ty, basedpyright, typing ratchet, Bandit gate, Vulture, gremlin check, governance and benchmark registry in the full-validation sequence | Passed; basedpyright 0 errors, 0 warnings, 0 notes; existing Bandit annotation warnings remain visible in the log |
| Deterministic benchmark suite | Seven cases passed; no model comparison |
| Full local `uv run --no-sync python -m tools.full_validation` | **Failed:** 4,052 passed, 52 failed, 11 skipped in 80.93 seconds |
| Direct socket probe | `socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)` raises `PermissionError: [Errno 1] Operation not permitted` |
| `git diff --check` and repository governance validation after integration | Passed |

The 52 failures occur in the existing Unix HTTP capture and prospective
server/session/controller paths. Socket creation is unavailable in this execution
environment. This is not a full-suite pass, and no tests, security rules, coverage
limits or platform gates were disabled. Supported hosted runners must run the
complete applicable matrix, mutation, profiling and security checks before merge.

The transient full log was `/tmp/rcagent-granite-full-validation.log`, SHA-256
`1d1ddffab90b975c2a5bc088a8cfefa9082dd400d07bf1486583d02a8bb6c904`.
That local path is not a durable hosted artifact; the receiving record must link
actual Actions logs and results separately.

## Agent review and repairs

Reviewer class is an agent panel, not independent human review. Author and
reviewer lanes are identified below; exact model service revisions were not
exposed. Reviewers used the selected specifications, repository constraints,
source/tests and concrete counterexamples. Shared model/tool context leaves
correlated-error risk; this is software review, not clinical, policy or licence
authority.

| Scope | Author | Independent review and disposition |
|---|---|---|
| Document adapter | `document_eval_review` | `granite_model_review` accepted final author commit `f5976e8c46342bba507dd98abce588af51e92467` and the exact hashes above; root also reviewed the boundary |
| Comparison adapter | `conductor_followup_audit` | `document_eval_review` accepted final author commit `66550365d656e598b099680f777d7c4918daf666`, reran 78 tests and verified hashes; root supplied and checked further counterexamples |
| Conductor registration and reconciliation | root | `conductor_followup_audit` reviewed ownership, historical/native evidence and dependency scope; material findings were repaired |

Document review exposed overridable string/dictionary equality and lookup paths
that could accept a withdrawn or wrong-case source, or hash inconsistent source
bytes. Repairs use D0's admitted source and concrete annotation primitives,
keys and containers. Bounded witness snapshots retain read-only `Mapping`
support while rejecting duplicates and dishonest length/iteration. The independent
reviewer reran all three original counterexamples on the final source and verified
byte equality with the root integration checkout; no required finding remains.

Comparison review exposed a string subclass that could manufacture correctness.
Concrete primitive/container validation now rejects it. A second regression
showed bounded plain-JSON booleans/floats in malformed predictions rejected the
whole ledger. They now produce invalid attempts while preserving all declared
known-slot denominators. Nonfinite, custom-object and oversized inputs still
fail admission. Both counterexamples failed before their repairs and are retained
as tests. No required finding remains from the final bounded review.

## What the software establishes

Document receipts bind supplied original/page byte witnesses to exact derived
UTF-8 spans, declared page dimensions and supported pixel-box structure. They do
not decode images or prove rendering, actual dimensions, transcription, visual
alignment, reading order or complete extraction. The fixtures are invented byte
witnesses, not real PDF/page renderings. DocLang grid conversion remains a later
qualified adapter.

Comparison receipts score predeclared labelled slots with supplied evidence;
they do not discover events/spans, establish reference correctness or equate
different temporal expressions. Reference-free test inputs, source/family split
checks, complete arm-by-case attempts, failure denominators, abstention and
unknown-overclaim counts are exercised. Invalid attempts are counted separately;
their unparseable answers have not received semantic review. Case and family
weights remain separate; no confidence interval is inferred from the tiny fixture.

The fixture contains six cases, three test cases in two families and nine stub
attempts. Each arm has 14 known and three unknown target slots. The hand-authored
stub outcomes are regression expectations, **not model performance measurements**.

## Remaining gates and rollback

Publish the reviewed tree, run exact-head required hosted checks and merge
normally, then reconcile receiving state and issues. Later work retains exact
runtime/model/data admission, rights and overlap checks, real execution, resource
measurement, blinded/adjudicated references, calibration and clinical authority.
No model is qualified by this increment. Track 19 and Track 20 remain open.

Revert the two independent adapters, tests and registration if required. Preserve
prior D0–D5 receipts, historical source identities and study protocols. No shared
schema, CI workflow, dependency or production runtime migration is involved.
