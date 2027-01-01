# Carepath production qualification and receiving — 1 January 2027

## Authority and scope

The owner requested concrete T02-09 tokens, T02-10 parser, T02-11 database and T03-09 renderer integration. This dated instruction supersedes the earlier example-only Carepath scope for these tasks. The earlier shared-tooling and source59 records remain unchanged. Carepath is a project-defined synthetic labelled directed graph; it establishes no clinical pathway standard or clinical validity.

## Qualified source

The pinned Mermaid monorepo source `fbf5bb7e94403a41544007d426d05703c801f4db` qualifies **36 of 39 installed-profile tasks** in the original 42-task plan. The four requested implementation tasks (T02-09, T02-10, T02-11 and T03-09) and their grammar/rendering qualification tasks (T02-12 and T03-10) pass. The [source-bound hosted evidence](./mermaid-conductor-hosted-20270101/53169959784/README.md) records 163 harness tests with actual Chromium, 294 Carepath tests, 82 Python tests and 9 Node provenance tests, plus successful build/types, lint and upstream units. Production grammar and rendering are qualified within the documented manual Carepath scope. Provider invocation and provider-driven production-diagram acceptance remain false: T04-07–09 remain open, and T04-10–12 apply only to the overlay.

The [production checkpoint](./mermaid-conductor-production-20270101.md) records the current instruction and exact evidence. Fresh local installation and current-head hosted receiving remain pending. Earlier workspace checkpoints and the separate BPMN, pedigree and provider lanes are preserved.

Source tree: `01994ffdff014a8c063ea7b69b61578cb0c15057`. Catalogue SHA-256: `b4ba0c34476be01b99cbd173dfc093e5faf51b4fe2cddb4998d99fd17bb70061`. [Source PR](https://github.com/edithatogo/mermaid/pull/5); [acceptance](https://github.com/edithatogo/mermaid/actions/runs/53169959784); [lint](https://github.com/edithatogo/mermaid/actions/runs/53169959764); [upstream units](https://github.com/edithatogo/mermaid/actions/runs/53169959917). The actual release-bundle baseline is `1bf6d9851eb8b90faeec0e7c42e0c756839551c4`.

## Evidence and receiving

The [artifact origin](./mermaid-conductor-hosted-20270101/53169959784/artifact-origin.json) indexes every original ZIP member and identifies the selected reports and all 36 original-byte receipts stored here. Uncopied members remain explicitly indexed; the archive is not described as fully imported. Receipts are evidence of their hosted checkout, not reusable runtime receipts for another checkout.

The receiving branch is `feat/carepath-production-receiving-20270101`, based on `967424c2b891acf2725826d935ae77889d9dbff7`. Commit the candidate Gitlink and matching record before executing the existing installation workflow body; it compares both index and committed Gitlinks. Record the actual local revision and then require the published final head's protected checks and Pinned workspace installation and T01-04 check. No local/current-head receiving pass or receiving PR is inferred here.

## Boundaries and rollback

The broader provider-driven production-diagram acceptance remains false. The separate provider PR, BPMN successor, Mermaid 13 pedigree and rcagent external-diagram profiles keep their own evidence. Rollback is a reviewed Gitlink/record revert; retain both source histories and all failed attempts.

## Source merge

[Mermaid PR 5](https://github.com/edithatogo/mermaid/pull/5) merged at `2027-01-01T17:16:57Z` as `c33f3c86a5e5fb55998249885a9af58479b0c60c`. Its tree equals the qualified head. The receiving Gitlink deliberately retains exact tested source `fbf5bb7e94403a41544007d426d05703c801f4db`. The [merge observation](./mermaid-conductor-production-receiving-20270101/source-merge-pr5.json) retains all 26 native check results; inherited label/review startup failures remain separately recorded.
