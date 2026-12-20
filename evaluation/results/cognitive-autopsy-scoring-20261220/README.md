# CAW20–22 synthetic scoring engineering receipt

Implementation PR: https://github.com/edithatogo/rcagent/pull/293

The tested production blob is `9f9028ac840f693e15e935ffe78c72a3e9dfa763`; the tested test blob is `2984fb0984f4dc1d3cffc0890f5919a097369ec1`. These exact bytes passed 54 focused synthetic contract tests with 94.11764705882354% combined line and branch coverage. Ruff check, Ruff formatting, ty, Bandit and Vulture completed with exit 0. Bandit's comment-parser warnings are retained in the validation record. The basedpyright process exited 137 without diagnostics; its strict gate remains unpassed. The full repository suite was not run by this author.

`validation.json` records the executed commands, versions, source identities, observations and limitations. `pytest.log`, `coverage.json` and `static-checks.json` preserve the corresponding outputs. `observed-pytest-e4cc99f.json` is a separate, earlier parent-observed 52-test run; it is not evidence for the later source revision. `authoring.json` retains the tests-first history and executor interruptions.

The scoring API consumes frozen synthetic source inventories and externally supplied reference ratings; it does not infer semantic truth or execute models. Naturally arising and injected error strata remain separate declared provenance. Output availability, all planned attempts, supported coverage, documentary material omissions, distinct support/error categories, false blocking and paired case-family resampling remain explicit. These unit observations do not establish model performance, clinical benefit or population validity.

Three-role agent review receipts are retained under `panel/`. These are attributed agent reviews, not independent human adjudication. Source-level findings are fixed; exact-head strict typing and required hosted checks remain receiving gates. No studies from PRs #289–291 were run or modified. No merge, branch pruning or protection change is included.
