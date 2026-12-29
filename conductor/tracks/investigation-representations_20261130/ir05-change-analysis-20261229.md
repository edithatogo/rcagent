# IR05: explicit change-analysis comparison companion

Date: 29 December 2026 (Australia/Brisbane).
Track 18; catalogue [#162](https://github.com/edithatogo/rcagent/issues/162);
method [#167](https://github.com/edithatogo/rcagent/issues/167).

## Bounded ownership and fit

This A2 leaf formats one replay-valid SEIPS view and an explicitly attributed
selection as deterministic Markdown. Its implementation base is
`ca9f5168495c86b457549d9cbc28ee1b1d24065b`. The owned paths are exactly:

- `tools/investigation_change_comparison.py`
- `tests/test_investigation_change_comparison.py`
- `conductor/tracks/investigation-representations_20261130/ir05-change-analysis-20261229.md`
- `packages/mermaid-investigation-diagrams/examples/change-analysis/seips_2_0_selection.json`
- `packages/mermaid-investigation-diagrams/examples/change-analysis/seips_2_0_comparison.md`

The example consumes the existing `examples/canonical/seips_2_0.json` view.
This leaf adds no canonical fixture, shared schema, SEIPS producer change,
renderer, engine, dependency, registry entry, policy or acceptance gate. Shared
Conductor navigation, receiving and publication remain integration work.

The existing SEIPS `comparison` relation requires the same placement kind in
opposite `as_done` / `as_imagined` views. A prior-versus-incident comparison may
instead involve two `as_done` snapshots. A separate selection preserves those
source meanings without changing the producer or fabricating a native edge.
A table is the useful representation for the explicit paired descriptions;
this companion does not add a diagram where no new topology is supplied.

## Method source and limits

Primary source checked on 29 December 2026:
[DOE-HDBK-1208-2012, July 2012, Volume I](https://www.energy.gov/documents/doe-hdbk-1208-2012vol1pdf),
section 2.6.6, printed pages 2-69 to 2-73. The handbook discusses comparison
with a prior or typical situation, or a specified model/design. It separates
identifying differences from evaluating their effects and notes that incomplete
information can prevent assessment of significance. This is method background,
not a claim about current policy, jurisdictional applicability or clinical
qualification. No published worksheet, figure or example is reproduced.

The companion preserves supplied assessments as canonical statement references.
It computes no same/different/causal verdict, ranking, score or chronology.
Calling a baseline `prior`, `typical` or `designed` is an attributed declaration;
it does not prove temporal order, representativeness or conformance to a design.
The source's original `as_done` and `as_imagined` labels remain visible.

## Public API and exact selection

```python
render_change_analysis_comparison(view: object, selection: object) -> str
```

The existing `verify_seips_view` must succeed before the selection is consumed.
It replays canonical admission and the complete producer, including optional
D2 input. A checksum alone is insufficient. Only the existing fully-local,
generated-synthetic admission is accepted; there is no cross-case join.

The top-level selection has exactly these fields:

```json
{
  "schema_version": "change-comparison-selection-1",
  "source_view_fingerprint": "sha256:<existing SEIPS view fingerprint>",
  "incident": {
    "snapshot_id": "<existing snapshot>",
    "author_role_id": "<canonical role>",
    "basis_statement_ids": [],
    "counterevidence_statement_ids": []
  },
  "baselines": [],
  "rows": []
}
```

This skeleton shows the shape only: at least one baseline is required. The
format version belongs to this local selection contract, not the canonical
safety-work schema or a new investigation view.

Every incident, baseline and row declaration has `author_role_id`,
`basis_statement_ids` and `counterevidence_statement_ids`. The author must be a
canonical role. The two lists contain unique canonical statement IDs. Optional
`uncertainty` is nonblank bounded text. Empty lists are permitted and shown as
not supplied; they do not imply absence of evidence. A statement may occur in
both lists or in differently attributed declarations without being reconciled
or counted as independent evidence. Original snapshot and placement attribution
is displayed separately from this selection attribution.

| Declaration | Additional required fields |
| --- | --- |
| Incident | `snapshot_id` names one existing snapshot. |
| Baseline | `id`, `label`, `snapshot_id`, `kind`. The nonblank label identifies the supplied baseline in readable form. `kind` is exactly `prior`, `typical` or `designed`. |
| Pair row | `id`, `baseline_id`, `incident_placement_id`, `baseline_placement_id`, `assessment_statement_ids`. Each placement ID is an existing placement or explicit JSON null. Assessment IDs are unique canonical statement references. |

Baseline and row IDs are unique within their collections. Multiple baselines
may name the same snapshot and multiple rows may name the same placement pair;
their separate attribution and uncertainty remain visible. The baseline snapshot
must differ from the incident snapshot. Each nonnull placement must belong to
its designated side's snapshot. When both sides exist, their placement kinds
must match. At least one placement is required per row; both-null rows fail.

A null side remains unresolved even when an assessment statement is supplied.
No placement is imputed from a matching canonical ID or a missing inventory
entry. Empty assessment references mean unassessed. Empty row selection means
no pairs were selected, not that no differences exist. Repeated placements
retain one canonical entity identity, and equal IDs imply no inferred result.
Unknown fields, unsupported versions, wrong-type references and a mismatched
source view fingerprint fail explicitly.

## Source visibility, dates and deterministic output

The Markdown includes source and selection fingerprints; incident/baseline
identity and both levels of attribution; paired descriptions with selected
canonical entity fields; supplied assessment text; per-side statement sources,
recording timestamps, review state and withdrawal; direct canonical outcome
evidence and its source acquisition timestamps; directly related canonical
relationship rationale and endpoint context; and inherited limitations.
Relevant source state remains visible, including excluded/late sources and
withdrawn evidence. No source is ranked or discarded because of that state.

No structured snapshot observation window is supplied by these SEIPS profiles.
Dates inside canonical statement or evidence text remain literal attributed
text. `provenance.recorded_at` is a statement recording timestamp. Source
acquisition timestamps remain acquisition timestamps. For SEIPS 3.0, linked D2
event, recording and recipient-availability clocks are displayed under their
own labels, including uncertainty and disagreement. Event minima/maxima,
recording time, step order, interfaces and `display_order` do not supply a
snapshot observation period or establish that a declared prior baseline came
first. Adding a typed observation-window source contract is outside this leaf.

The JSON appendix retains the complete canonical record, method specification,
optional D2 input and assembled timeline, and literal supplied selection.
Readable text is escaped for Markdown; no supplied text becomes markup.
Exact string values and order within source arrays remain in the appendix.
Tables sort declaration IDs for stable lookup, not chronology. Inputs are not
mutated. A selected statement displayed once in a reference catalogue can be
referenced by several sides; that catalogue is not an evidence-independence count.

Each input and the complete Markdown output is limited to 2 MiB of UTF-8 bytes.
Baseline declarations are bounded by the existing `MAX_NODES` (160), pair rows
and each statement-reference list by `MAX_EDGES` (256). Over-limit complete
results fail instead of dropping context. Existing canonical/SEIPS/D2 limits
continue to apply.

## Local CLI

```sh
python -m tools.investigation_change_comparison VIEW.json SELECTION.json
```

The standard-library CLI reads two bounded regular local JSON files and writes
the complete Markdown only to stdout after validation. Duplicate JSON keys,
invalid UTF-8, unsupported/nonfinite JSON, oversized files and invalid contracts
fail with status 2 and a concise stderr diagnostic; no partial Markdown is
written. It does not fetch source data, write files, publish, render a browser
diagram or alter a source view.

The committed example is reproduced with:

```sh
python -m tools.investigation_change_comparison \
  packages/mermaid-investigation-diagrams/examples/canonical/seips_2_0.json \
  packages/mermaid-investigation-diagrams/examples/change-analysis/seips_2_0_selection.json
```

## Functional scope and local execution evidence

Focused cases cover prior/typical baselines sharing `as_done`, a designed
baseline with its original viewpoint, independently attributed repeated pairs,
same-entity placements, a null side, unassessed/empty selections, visible
source disagreement and withdrawal, direct outcome evidence without a statement,
optional D2 clocks, literal text, complete appendix retention, determinism and
nonmutation. Rejections cover source replay
failure including rehashed alteration, wrong fingerprints/types/fields,
duplicate IDs, wrong-side placements, different placement kinds, both-null
pairs and byte/count limits. CLI cases check clean failure and no partial output.

Local focused execution, static checking, independent agent review and hosted
receiving are separate evidence. This companion does not complete a clinical
investigation, prove source truth or provide clinical, legal, privacy,
organisational or operational acceptance. Issue #167 is not closed by this leaf.

Execution on 29 December 2026 used the existing locked Python 3.12.16 at
`/workspace/scratch/317278779c83/rcagent-decision/.venv/bin/python`, with the
working directory set to the isolated `rcagent-change-analysis` worktree.
An import check resolved `tools.investigation_seips` to this worktree's source,
not the environment's sibling checkout. No dependencies were installed or changed.

| Check | Observed result |
| --- | --- |
| Focused `pytest -q tests/test_investigation_change_comparison.py` | 63 passed in 4.80 seconds. |
| Ruff check on the new formatter and test module | Passed. |
| ty check on the two new Python files, with the locked interpreter supplied through `--python` | Passed. |
| Strict basedpyright on the same files, with the locked interpreter supplied through `--pythonpath` | 0 errors, 0 warnings, 0 notes. |
| Public module CLI against the existing canonical SEIPS 2.0 example and committed selection | Output exactly matches the committed Markdown, checked by the focused suite. |

The first functional run passed 62 cases before the direct-outcome-evidence
case was added; no functional test failure was observed. The initial formatter
typing check reported one unknown empty-set element type, corrected with an
explicit `set[str]` annotation. The initial combined Ruff check reported four
test parametrization tuple-style diagnostics, corrected without rule changes.
The first combined basedpyright command omitted `--pythonpath`, failed to resolve
the installed pytest package from this separate worktree, and emitted 53
cascading import/unknown-type diagnostics. Supplying the existing locked
interpreter resolved that command-environment issue. No baseline, exclusion,
ignore, allowance or policy cap changed.

These are bounded local functional/static results. Independent agent review,
integration, hosted receiving and publication are pending at this implementation
freeze; they are not inferred from these local passes. The structured snapshot
observation-window gap remains explicit and is not repaired by reinterpreting
recording or D2 clocks.
