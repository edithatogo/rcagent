# Receiving-only Quality repair

Input public source: `ef04a29820a27c9ef3d6d9c2db517e1679867b7c`; equivalent local input: `8e6deea025773ba3fa4a6f9af3436498d885e0d9`. [Quality workflow53284292867](https://github.com/edithatogo/rcagent/actions/runs/53284292867) failed on three literal U+200D characters in a retained review JSON quotation and Windows checkout of deeply nested retained evidence paths.

The repair preserves the full original ten-file independent review archive; changes only the JSON encoding of three characters, with exact parsed-value equality; and enables `core.longpaths` only on the ephemeral Windows runner before checkout. It changes no package implementation, schema, acceptance threshold, guard rule, action pin, matrix or permission.

The existing Unicode guard reproduced all three findings before the change and passed across the whole repository afterwards. Static YAML comparison confirms that removing the new conditional step restores the prior workflow. Independent review passed25 bounded source/evidence checks. Actual Windows checkout and the subsequent complete Quality workflow still require hosted execution; local checks do not establish those results.

`repair-execution-evidence.zip` retains the original failed job logs, local red/green and static receipts, initial setup mistake, newline-transport correction and independent review. The original Windows connector text includes156 carriage returns; its exact bytes and initially normalized representation are both retained. No job log was fabricated or re-executed for that correction.
