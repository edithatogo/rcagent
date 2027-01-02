# Bounded E2 mutation qualification

This study measures whether existing named tests detect fourteen prespecified
functional faults. Twelve targets are the original E2 protocol targets. Two
additional controls exercise the amended source-bound geometry and renaming
oracles. The additions were selected before execution after independent review
of the first generated-test attempt.

The production input is
`5b1849dd56059c9b2ac2d155174824d413445c43`. Only the generated test and its
generator are taken from the separate oracle revision
`9c212b546e4b615f462122a3b1907069e2c39d0d`; production source is unchanged
between those revisions. All other package files come from the production
input. `freeze-1.json` records the complete effective package inventory, exact
literal substitutions, source and mutated-source digests, selected test names,
commands and runner digest before execution.

## Method

`run-mutations.py` uses Python's standard library to materialize the pinned Git
package in an isolated temporary directory. Each target gets a fresh copy and
links to the already installed dependencies. It performs no install or network
operation. The actual Node version and relevant installed dependency versions
are retained with each attempt.

For each target the runner first executes its exact selected existing Node test
on unmodified source. After that baseline passes, it applies exactly one frozen
literal substitution, checks the resulting JavaScript syntax and executes the
same command. Each subprocess has a 60-second limit. The runner stops only its
own process group if that limit is exceeded. Actual stdout, stderr, timestamps,
exit codes, digests and complete mutated source are retained. The full
disposable package copy is removed after its receipts are written.

A kill requires a passing baseline, a successful syntax check, normal Node
test-failure exit status 1, and failure of the exact selected named test with an
assertion diagnostic or one of the explicitly allowed pedigree domain-error
classes. A syntax/import error, generic `TypeError`, unmatched substitution,
skipped or absent selected test, timeout, abnormal process exit or survivor is
reported separately and remains in the denominator. There are no post hoc
equivalence exclusions. The gate requires fourteen passing baselines and
fourteen kills. The original twelve and two oracle controls are reported
separately.

M13 redirects both an output edge's child identifier and endpoint to the same
wrong existing child. It targets the reviewed defect where output-internal
agreement could mask disagreement with supplied canonical parentage. M14
changes the reported rank of Q-prefixed nodes in the prespecified same-length
renaming case. It targets the amended comparison of inverse-normalized node,
edge and union geometry. Canvas dimensions are not part of that comparison.

## Reproduction

Run from the repository root with an existing compatible Node installation and
the dependencies already installed from the package lockfile. Use a fresh
temporary attempt directory; the runner refuses to overwrite a prior attempt.

```sh
python3 conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/e2/mutation/run-mutations.py execute \
  --repository . \
  --manifest conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102/experiments/e2/mutation/freeze-1.json \
  --output /tmp/pedigree-e2-mutation-reproduction \
  --dependencies packages/mermaid-clinical-diagrams/node_modules
```

The manifest was created with the same runner's `freeze` operation. A method or
source change requires a separately named manifest and attempt; the original
files remain evidence. Do not infer a run result from the presence of this
protocol or manifest: actual results are in the attempt's `summary.json` and
raw receipts.

## Interpretation limits

These are integrator-authored automated checks on original synthetic fixtures,
reviewed independently by agents. They are not clinical validation, independent
human observations, general mutation coverage, a security assessment, or a
claim that all possible implementation faults are detected. Each result is
limited to its frozen fault, selected test, source revision and observed host.

The original generated evaluation's 102 passing tests used weaker oracles. Its
receipts remain in `../attempt-2/`; the review probe and resolution are in
`review/`. They are not silently replaced by the amended checks.
