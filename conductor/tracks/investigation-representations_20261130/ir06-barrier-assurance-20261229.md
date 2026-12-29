# IR06 A1 — barrier assurance matrix

## Status and context

Status: **implemented; focused source validation passed; panel and hosted receiving pending**.
The initial contract checkpoint was written before implementation. This is the next bounded A1 companion
view authorised by the owner's continuation on 29 December 2026, Australia/Brisbane.
Base: `ca9f5168495c86b457549d9cbc28ee1b1d24065b`. IR06 remains owned through
[#168](https://github.com/edithatogo/rcagent/issues/168) and
[#169](https://github.com/edithatogo/rcagent/issues/169), under catalogue
[#162](https://github.com/edithatogo/rcagent/issues/162).

The prior recommendation is recorded in
[PR #337](https://github.com/edithatogo/rcagent/pull/337) at
`8433f12e6fd5568d63ed58f4f5facad734850763`. The current source already contains
the received IR06 barrier bindings, scoped assessments and replay validators.
This increment makes those records easier to compare; it does not supply a new
assessment, canonical entity, diagram grammar or action workflow.

The decision-display correction is frozen in its separate receiving lane. This
is the sole active new implementation leaf in Track 18. No competing IR06 PR
was found in the current open-PR inventory; #336 and #337 retain their scopes.

## Owned files and reuse

Own only:

- `tools/investigation_barrier_assurance.py`
- `tests/test_investigation_barrier_assurance.py`
- this contract and its validation/receiving update
- `packages/mermaid-investigation-diagrams/examples/barrier-assurance-sre.md`

Reuse `verify_bowtie_view` and `verify_swiss_cheese_view` to replay the complete
source view before formatting. Reuse the existing bounded JSON contract and
the literal `reading.barrier_bindings`, canonical record and method specification.
The existing validators retain synthetic-only, fully-local safety-work 1.1
admission and exact source/fingerprint consistency. A checksum alone is not
semantic replay or authentication.

Do not modify shared producers, schemas, Mermaid registries/renderers, portable
method guides, dependencies, thresholds, baselines or another worker's files.
The output is Markdown using the standard library; it is not another
`investigation-view-1` method and needs no renderer dispatch entry.

## Bounded contract

```python
render_barrier_assurance_matrix(view: object) -> str
```

Accept exactly one replay-valid `bowtie` or `swiss_cheese` view. Both existing
Swiss presentations are supported. Do not join views or canonical cases.

The output contains:

1. Source method/profile, canonical-record fingerprint and source-view fingerprint.
2. One inventory row per unchanged barrier binding, with factor/action and placement IDs.
3. Separate placement-assessment and assessment-evidence rows; conflicting statuses
   remain separate, with their original authors, basis, counterevidence and uncertainty.
4. Complete selected statement text with source identity, screening/lateness,
   author, recording time, review/withdrawal and uncertainty visible in a table.
   Selection follows direct method references, assessment basis/counterevidence,
   bound factor statements and action recommendations; no ranking is added.
5. Canonical action implementation, effectiveness, owner and implementation evidence
   in separate columns.
6. Complete canonical source, method specification and barrier bindings in a literal
   JSON appendix, preserving selected statements, source review/exclusion/withdrawal
   context, relationship rationale and every action field without truncation.
7. Inherited source-view limitations and an explicit explanation of missing fields.

Identity and placement counts describe selected records, not independent controls
or adequate protection. Stable presentation order does not create chronology.
No aggregate barrier verdict, probability, causal finding or effectiveness score
is computed. A valid zero-control Bowtie yields an empty selected inventory,
without asserting that real barriers are absent.

### Information the current profiles cannot supply

The existing placement status is one of `unknown`, `failed`, `effective` or
`unassessed`. The profiles have no structured presence, use/bypass, degradation,
assessment-date or barrier-owner field. Those fields remain explicitly not
supplied. Descriptions such as absent, unused or degraded remain in the complete
selected statement text; they are not coerced into a new categorical status.

An assessment author is not a barrier owner. The canonical action owner is
displayed as an action owner. A statement's `provenance.recorded_at` is its
recording time, not an inferred assessment date. Action implementation evidence
does not establish use, inspection or effectiveness.

Markdown cells escape supplied formatting and HTML. Line breaks are displayed
as line breaks; exact original text remains in the source appendix. The input
and output retain the existing 2 MiB envelope bound; overflow fails explicitly.
The formatter is deterministic and read-only, and never edits its input.

## Positive and negative acceptance cases

Use the existing generated-synthetic Bowtie and defence fixtures. Check:

- repeated barriers and shared canonical references without independent-control counts;
- contradictory placement statuses and complete basis/counterevidence;
- implemented-but-ineffective actions without changing placement assessments;
- absent/unused/degraded wording preserved without inferred structured status;
- recording times and assessment authors kept distinct from unavailable dates/owners;
- empty Bowtie controls, both Swiss presentations, Unicode and literal Markdown text;
- deterministic output, input immutability and exact source-context preservation;
- rejection of wrong methods and malformed, stale or rehashed interpretation changes;
- bounded CLI reading and output, with no writes or network calls.

Run the focused formatter tests and applicable format/lint/strict typing checks.
No numerical model, broad security/mutation campaign or browser harness is needed
for this source-only Markdown formatter. Agent-panel review and final receiving
checks remain required before claiming repository acceptance. No clinical,
operational or measured browser-layout qualification follows from this increment.

## Usage and example

From the repository root in the locked validation environment:

```sh
python -m tools.investigation_barrier_assurance \
  packages/mermaid-investigation-diagrams/examples/canonical/bowtie_sre.json
```

The command writes the matrix to standard output. Shell redirection may save a
local report. The committed SRE example is generated by this command from the
unchanged canonical fixture; its historical source timestamps remain source data.

## Validation and receiving

The 29 December 2026 local execution used the existing locked environment:
CPython 3.12.16, pytest 9.2.0, Ruff 0.17.4, ty 0.0.108 and basedpyright 1.40.2.
The sibling environment's Python imported the formatter from this isolated
worktree; no dependency or lockfile changed.

| Focused check | Result |
| --- | --- |
| `python -m pytest -q tests/test_investigation_barrier_assurance.py` | 33 passed in 2.84 seconds; exit 0 |
| `ruff check tools/investigation_barrier_assurance.py tests/test_investigation_barrier_assurance.py` | Passed; exit 0 |
| `ruff format --check` on the two Python files | Both formatted; exit 0 |
| `ty check` on the two Python files, using the locked Python | Passed; exit 0 |
| `basedpyright` on the two Python files, using the locked Python | 0 errors, 0 warnings, 0 notes; exit 0 |
| Module entry point against unchanged `bowtie_sre.json` | Exit 0; generated example is byte-for-byte equal in the focused test |

Retained failure history: the first run had 29 passes and four failures because
the test reader compared escaped Markdown fingerprint cells to raw strings;
Ruff also identified eight missing parenthesised string-concatenation groups.
The next run retained four test-reader failures for a leading blank line before
the source-identity table. The table reader was corrected to compare literal
rendered cell values and the first table within a section. No validation gate,
schema, expected source state or threshold was weakened. Both typing checks
passed at each executed checkpoint.

The acceptance review then requested complete selected source wording outside
the JSON appendix. The visible statements table and its provenance/source-state
assertions were added, the example regenerated, and all five checks rerun on
the final source bytes. Local raw logs and the four-file freeze manifest are
retained separately for the coordinator's receiving record. The source identities
at that checkpoint are:

| Owned source | Git blob | SHA-256 |
| --- | --- | --- |
| `tools/investigation_barrier_assurance.py` | `31dda5732b5f17eaf208a373435cef99f1988203` | `190a21232f2a912e81a3253189d42513ca0c7971ca4d3caa89e9e89d9ea79b32` |
| `tests/test_investigation_barrier_assurance.py` | `7ea8d9e192edd8cc1c7032e173a821887c212068` | `5971af04ba28532c50ef5400cdfd764f07e2b5722c738d66281c34730b565fbb` |
| `packages/mermaid-investigation-diagrams/examples/barrier-assurance-sre.md` | `e9b1f019e1ec5a1f67e9f2a4cae4801f8653f70a` | `c9f9fc8863b54bbd864f91d338e5b3087c1fdad6fac13a49670247c644b0eb5c` |

The unchanged SRE source view is 141,497 bytes, Git blob
`85e4e778c65bde14d200bfc59618fba0d40d775b`, SHA-256
`154e292eb00ef8b5a861665133ee5acc864d2678427bbc62b6ff72e904f838b1`.
Its generated Markdown example is 34,183 bytes. These identities concern local
source replay and formatting only; no new browser/rendering measurement follows.

Three-role agent review and hosted receiving remain pending. No broad assurance,
security, mutation or browser campaign was run for this increment. The source
validators' generated-synthetic declaration is not proof of de-identification.
The implementation agent has not committed, published, merged or closed any
owning issue.

## Rollback

Remove the isolated formatter, its focused tests and generated example. Preserve
the original view producers, canonical records, accepted IR06 contracts and
historical receipts. No record migration or renderer rollback is required.
