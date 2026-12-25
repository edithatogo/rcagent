# Synthetic HEAPS shadow arithmetic controls

These visible development fixtures exercise the H6 scorer. Scores, reviewer
identities and times are manufactured; no human workload, clinical performance
or operational study is represented. The two case IDs replay the same frozen
H3 case and deliberately share one case family.

The plan fixes four slots (two cases by two conditions). Observations supply
two completed assessments and one failure; the fourth slot is absent and must
remain not_run. The deliberately poor assisted assessment includes an omission,
an unsupported and an uncertain claim, a distorted concern, a missed escalation
and a false alert. Completed actions have no demonstrated effectiveness.

The case digest identifies ../heaps/canonical/base-case.json. Declared packet
digests identify ../heaps/packet/base-manifest.json; they do not establish a new
producer run. The scorer explicitly labels packet identity as unverified.

Raw plan SHA-256:
14bfa3cc4aca30af31c931b3d8afab8c3522d0401ab9fe259ef6ed25a508cc76.
See [the protocol](../../../evaluation/heaps/h6-shadow-protocol.md) for the rubric,
denominators, API/CLI reproduction and held operational claims.
