# Independent Checkpoint B oracle authoring

Authored 25 new synthetic scenarios before executing any production component against them. Existing D0/D1/D2 fixture shapes and D3 tests were read to match public contracts. No new Frontier implementation was inspected, no expected value was derived from production output, and no production import or execution occurred while authoring. Python standard-library JSON, UTF-8 encoding and SHA-256 calculated mechanical serialisation, offsets and fingerprints only.

Frozen artifact: `tests/fixtures/frontier-assurance/checkpoint-b.json`

SHA-256: `30472b20d0069104cb678448a18e8fa2f4a4d5786c26ea285b930c1a5bb025fc`

Base: `d67809c75f63098746b282b7cbc45c784ffc74ee`

Counts: D0 6, D1 8, D2 5, D3 6; 25 authored scenario groups. These are visible synthetic development probes. Unique groups are not empirically independent samples and are not an untouched clinical holdout. The oracle has accepted, rejected, unknown and mixed outcomes; positive errors and missed/invalid outputs must remain in the report denominator. If an authored label is challenged, preserve this frozen artifact and write a prospective correction with a reason instead of editing it silently.

The schema contains full canonical component inputs and compact literal expected projections; top-level `comparison_rules` defines projection and sorting. Parent owns the adapter and its tests.

First successful materialisation: 20 December 2026, Australia/Brisbane. The earlier process creation failed during the executor disconnect and did not execute this authoring command.

Recovery: the host was subsequently replaced and cleared local files. This copy was reconstructed from the preserved authoring command and verified byte-identical against the frozen SHA-256 before any production execution.
