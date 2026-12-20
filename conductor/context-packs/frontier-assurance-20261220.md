# Bounded context: Frontier Assurance continuation

- Repository: edithatogo/rcagent; Track 13 frontier-assurance_20261113; issue #125.
- Baseline: d67809c75f63098746b282b7cbc45c784ffc74ee (master).
- Source branch: feat/frontier-assurance-composition-20261220.
- User authority: implement, use Ponytail full/TDD, complete three-role review,
  publish reviewed implementation PRs. Other agents own receiving, integration,
  merge and pruning. No spend or protection changes.
- Read AGENTS.md, CONSTRAINTS.md, the track plan and
  [composition contract](../tracks/frontier-assurance_20261113/composition-contract-20261220.md).
- Reuse native D0–D3, Track 20 scorer, Track 17 strict decoder, Track 14 action
  validator and existing repository workflows. No new framework/solver/verifier.
- Owned code: tools/frontier_assurance.py, frontier_checkpoint.py,
  frontier_comparison.py, the small bounded fingerprint seam in
  tools/timeline_comparison.py, tests/fixtures/frontier-assurance and associated
  test files, this context and this track's additive handoff/evidence.
- Preserve independent literal oracle bytes and all historical qualification
  records. Public fixtures remain visible synthetic development examples.
- Adjacent open PRs #289–300 have separate owners. In particular #292/#293 own
  semantic support/ratings and #294 owns document study extensions; do not
  duplicate their files or receive them from this lane.
- Implementation and synthetic threshold passes do not complete empirical,
  clinical, host-isolation, workflow or operational qualification.
- Follow the [implementation record](../tracks/frontier-assurance_20261113/implementation-20261220.md)
  for exact source/review revisions, test outcomes and unresolved gates.
