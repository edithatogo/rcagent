# CAW09 semantic support engineering evidence — 20 December 2026

The exact final code and test blobs are recorded in `validation-typing-final.json`. This opt-in adapter reuses D3 and distinguishes source membership from controlled/supplied semantic support; it is not a qualified clinical or neural verifier.

## Observed final validation

- 61 focused synthetic tests passed in 14.85 seconds.
- Combined statement/branch coverage is 93.731343% (219/229 statements, 95/106 branches); the existing 90% floor is unchanged.
- Ruff check/format, ty, Bandit and Vulture passed.
- Correct basedpyright 1.40.2 public launcher `index.js`: two files, zero errors and zero warnings, 5.346 seconds.
- The retained first correct strict run found seven diagnostics. Existing TypeGuards now precede exact builtin-type checks, a redundant string check is removed, and the test accumulator is annotated. No admission assertion, configuration, baseline or dependency was relaxed.
- Full coverage JSON, raw red/final strict JSON, focused stdout and commands are retained here.

## Evidence history and review

`validation-status.json` retains the first real fixture failure and the corrected 61-pass result. `validation-formatted-source.json` and its logs retain the subsequent formatted-source checks and historical wrong-launcher exit137; those failures have not been relabelled successful. `validation-typing-final.json` supplies the final exact-source receipt.

Three separately attributed agent roles and their original findings remain unchanged in `panel/`. The source defects involving cited witnesses, escaped-byte budgeting and withheld diagnostic fingerprints were repaired. All three final typing followups are retained unchanged and found no new issue; panel attribution is separate from author-observed runtime results. Agent reviews can share correlated errors and are not independent human review.

Current-head full hosted/receiving gates remain separate from these scoped results. No full repository suite pass is claimed.

## Scientific limits

These are overlapping synthetic engineering tests, not independent scientific samples. No model was executed, empirical threshold calibration established, encoder/neural advantage measured, clinical truth certified or frozen study restarted. The exact comparison, admitted datasets and run prerequisites remain in the contract. No PRs #289–291 file/ref, repository protection, dependency or shared Track 12 plan was changed.
