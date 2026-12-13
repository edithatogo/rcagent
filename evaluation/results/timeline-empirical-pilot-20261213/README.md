# Empirical pilot integration evidence

This folder binds the 13 December 2026 development increment across Tracks 19
and 20. The [Conductor reconciliation](../../../conductor/reconciliation/20261213-timeline-empirical-pilot.md)
explains the results, interpretation, remaining work and receiving boundary.

- [Paired original/native/Docling document pilot](../document-timeline-pilot-20261213/README.md): six invented pages, 23 known slots and seven unknowns per text condition.
- [Learned clock roles](../timeline-learning-20261213/README.md): 12 scoring cases across four methods, with 29 known and seven unknown slots per method; fixed-hour confounding and unknown overclaims retained.
- [Compact generator](../timeline-generator-20261213/README.md): twelve initial native-load failures retained, followed by twelve returned generations under a separately frozen repair; four admitted and eight invalid, with all 72 combined rows retained.
- [Labelled public temporal data](../temporal-data-review-20261213/README.md): original source/rights inventory and first-128-train/first-32-validation MAVEN-ERE relation experiment.
- [Integrated software validation](./integrated-validation.json) and [its complete compressed log](./integrated-full-validation.log.gz), after the separately received blood-gas PR #233.
- [Earlier local validation](./validation.json) and [its original compressed log](./full-validation.log.gz) remain unchanged.
- [Concrete frontier execution handoff](./frontier-handoff.md), with frozen source/messages and the missing provider inputs.
- [Published pre-execution source trees](./publication-freezes.json): each local commit has a byte-equivalent Git tree; remote commit metadata and publication time differ from the local freeze.

Model-free software checks and empirical qualification are separate. No clinical
case, frontier call, laptop qualification or hosted model inference is established
by these results. The native pull request and its exact-head checks remain the
authority for merge and receiving; source files do not predict future GitHub state.
