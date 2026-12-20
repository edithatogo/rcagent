# CAW09 support validation evidence

These are synthetic engineering checks for issue #116 and PR #292. The adapter adds scoped three-way support assessment using the existing D3 boundary. No model was executed, no empirical calibration was performed and no clinical data or frozen PR #289–291 study was used or changed.

## Exact executed source

The final formatted production blob is `d299cb8fa601a465beda695b3c9d592924847df3`; the tested fixture blob is `4e9f194949fb75f8bea78f9c7c91070f2928a0c7`. The current validation receipt binds those exact bytes. Ruff formatting/import sorting followed the reviewed implementation. The original review records remain unchanged and retain their exact reviewed revisions.

| Check | Observed result |
| --- | --- |
| Focused synthetic tests | 61 passed, 1 inherited-plugin warning, 6.29 seconds |
| Combined statement and branch coverage | 93.731343%; unchanged 90% gate passed |
| Statements / branches covered | 219/229 and 95/106 |
| Ruff check / format | Passed after fixing one test import-format finding |
| ty | Passed |
| Bandit / Vulture at 80% confidence | Passed |
| Basedpyright | Exit 137, no diagnostics; no strict pass inferred |
| Hosted current-head quality gates | Separate pending result |

`validation-status.json` and `pytest-final-output.log` retain the earlier actual 61-pass run and preceding fixture failure. `validation-formatted-source.json` and `pytest-formatted-source.log` retain the later coverage run and scoped gate results. Earlier interrupted checks remain recorded; later successful executions do not rewrite their history. The temporary detailed coverage JSON was lost before retrieval when the executor disconnected; the complete coverage stdout and observed aggregate remain.

## Review

The panel contains separately attributed acceptance, safety/privacy and evidence-integrity agent reviews. Findings about borrowing uncited support, escaped-byte budgeting and diagnostic fingerprint leakage were fixed. An executed fixture failure was corrected by taking the exact admitted D3 citation. Production admission was not weakened.

The three roles reviewed source boundaries and evidence, with their stated execution abstentions. Agent reviews can share errors and are not human clinical adjudication. `panel/aggregate.json` records the current disposition.

Engineering acceptance remains held for a successful strict basedpyright check and current-head hosted gates. The 61 overlapping checks are not independent scientific observations. Encoder/neuro-symbolic model qualification, held-out comparison and clinical validity remain separate empirical prerequisites.
