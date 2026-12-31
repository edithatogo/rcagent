# Hosted receiving checkpoint before the runtime-policy merge

[Run 52978215330](https://github.com/edithatogo/rcagent/actions/runs/52978215330)
passed the actual pinned-workspace installation check and fresh T01-01–04
receipts for Mermaid `59baaad3910778091ea6f05c932940df7a129e67` and nested
Conductor `6e8f9a860bcdd6a2c423473c12e745200688c633`.

The PR head was `59241d3a776f8f375141355671a1fd915a4f9272`. Actions tested
merge revision `ebe2a4e4ab774d1fe4a33f9fb8c036b7a17ee6fe`, whose parents are
master `2d15f86719b2380e748a62875e752c988450f5bf` and that PR head. Its tree
`a44cb8512c6d5e5aa37d734ec0035e62c65f70d5` matches the published PR tree.

The owner subsequently merged the Python runtime-policy migration as master
`7d2f68e162b38972aa862816eb709f7d34b00986`. Incorporating it requires fresh
current-head rcagent checks. This prior checkpoint does not establish those
later checks, despite the Mermaid pin being unchanged.

The 27 original artifact members are retained. JSON reports and receipts have
their original bytes; `.log.json` envelopes preserve each original log as the
UTF-8 `text` field with its original SHA-256. [artifact-origin.json](./artifact-origin.json)
records every member, the source identities and artifact digest. The parent
receiving directory's `sha256.json` covers this directory too.

This is installation acceptance only. The separate Mermaid hosted acceptance
establishes the 30 infrastructure tasks and full real-browser-enabled harness.
