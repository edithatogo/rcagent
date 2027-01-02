# Executed verification commands and retained failures

The authoritative ledger is `new-verification/commands.jsonl`. Each entry records exact argv, cwd, UTC start, exit code, duration and raw input/output locations and SHA-256. Raw streams are gzip-compressed; the ledger hashes their uncompressed bytes. Heredoc bodies are preserved as stdin logs. No source producer was run except the authorised unchanged E5 score analysis over existing responses.

## Principal commands

### R004-manifest-hashes — exit 0

```bash
python3 /home/agent/cm01-d/review-e3-e5/scripts/check_manifests.py
```

Cwd: `/home/agent/cm01-d/review-e3-e5`. Raw stdout: `logs/R004-manifest-hashes.stdout.log.gz`; stderr: `logs/R004-manifest-hashes.stderr.log.gz`.

### R008-retained-recount — exit 1

```bash
python3 /home/agent/cm01-d/review-e3-e5/scripts/recount_retained.py
```

Cwd: `/home/agent/cm01-d/review-e3-e5`. Raw stdout: `logs/R008-retained-recount.stdout.log.gz`; stderr: `logs/R008-retained-recount.stderr.log.gz`.

### R017-retained-recount-completed — exit 0

```bash
python3 /home/agent/cm01-d/review-e3-e5/scripts/recount_retained.py
```

Cwd: `/home/agent/cm01-d/review-e3-e5`. Raw stdout: `logs/R017-retained-recount-completed.stdout.log.gz`; stderr: `logs/R017-retained-recount-completed.stderr.log.gz`.

### R018-prepare-frozen-e5-score-inputs — exit 0

```bash
python3 /home/agent/cm01-d/review-e3-e5/scripts/prepare_e5_replay.py
```

Cwd: `/home/agent/cm01-d/review-e3-e5`. Raw stdout: `logs/R018-prepare-frozen-e5-score-inputs.stdout.log.gz`; stderr: `logs/R018-prepare-frozen-e5-score-inputs.stderr.log.gz`.

### R019-e5-frozen-score-replay — exit 0

```bash
python3 /home/agent/cm01-d/review-e3-e5/new-verification/e5-frozen-method/analyse.py --responses /home/agent/cm01-d/review-e3-e5/new-verification/e5-frozen-inputs/R01.json /home/agent/cm01-d/review-e3-e5/new-verification/e5-frozen-inputs/R02.json /home/agent/cm01-d/review-e3-e5/new-verification/e5-frozen-inputs/R03.json --output /home/agent/cm01-d/review-e3-e5/new-verification/e5-score-replay
```

Cwd: `/home/agent/cm01-d/review-e3-e5`. Raw stdout: `logs/R019-e5-frozen-score-replay.stdout.log.gz`; stderr: `logs/R019-e5-frozen-score-replay.stderr.log.gz`.

### R020-e5-complete-json-parity — exit 0

```bash
python3 /home/agent/cm01-d/review-e3-e5/scripts/compare_e5_replay.py
```

Cwd: `/home/agent/cm01-d/review-e3-e5`. Raw stdout: `logs/R020-e5-complete-json-parity.stdout.log.gz`; stderr: `logs/R020-e5-complete-json-parity.stderr.log.gz`.

### R032-current-manuscript-binding-completed — exit 0

```bash
python3 /home/agent/cm01-d/review-e3-e5/scripts/audit_current_manuscript.py
```

Cwd: `/home/agent/cm01-d/review-e3-e5`. Raw stdout: `logs/R032-current-manuscript-binding-completed.stdout.log.gz`; stderr: `logs/R032-current-manuscript-binding-completed.stderr.log.gz`.

## All nonzero exits in this new verification

| Label | Exit | Explanation | Raw stderr |
| --- | ---: | --- | --- |
| R008-retained-recount | 1 | Two row-order comparisons failed in the first audit: authored E4-03/E4-05 order was incorrectly imposed on projected R inputs. Original failed result and script are preserved. R017 uses the exact hash-bound projected corpus, verifies its row content/oracles against the authored corpus and passes all 560 checks. | `logs/R008-retained-recount.stderr.log.gz` |
| R009-inspect-order-and-e5 | 1 | Inspection helper stopped with ValueError for an absent comment delimiter. No source execution occurred; corrected read in R010/R011. | `logs/R009-inspect-order-and-e5.stderr.log.gz` |
| R013-corrected-retained-recount | 1 | Audit helper assumed every projection check contained expected; three explicit-rejection checks use a different shape. Corrected only the audit script; failed stderr and script preserved. | `logs/R013-corrected-retained-recount.stderr.log.gz` |
| R015-retained-recount-final | 1 | Audit helper assumed unsupported E4-06 had numerical oracle arrays. Its deliberate unsupported record has none. Corrected only the audit script; final successful recount is R017. | `logs/R015-retained-recount-final.stderr.log.gz` |
| R021-claim-map-and-policy-locations | 1 | Lookup guessed a repository-root manuscript directory. rg returned 2 for that missing directory and Python raised FileNotFoundError. Actual manuscript is below the programme directory; read successfully at R022. | `logs/R021-claim-map-and-policy-locations.stderr.log.gz` |
| R030-current-manuscript-binding-review | 1 | Audit helper did not yet recognise D CSV artifact_path/artifact_bytes/artifact_sha256 column names. Original script/raw outputs preserved. Explicit schema mapping in R032 passes all rows. | `logs/R030-current-manuscript-binding-review.stderr.log.gz` |
| R034-final-source-and-log-validation | 1 | Closing validation detected a concurrent D manuscript edit (other four reviewed files and pinned R/M/C sources unchanged; all raw-log hashes passed). First review and failed closing receipt preserved. R035/R036 inspected and accepted the bounded document delta by a new hash; this was not a producer or integrity failure. | `logs/R034-final-source-and-log-validation.stderr.log.gz` |

The first failed recount result and three versions of its audit script are retained under `new-verification/`; the first current-map checker and the first manuscript review/closing receipts are also retained. Nonzero exits include reviewer helper errors and a concurrent working-tree change alert; they are not new comparator, reader or production outcomes. No failed exit is reported as a passed command.

The pre-reset logs were lost; `prior/` preserves only explicitly labelled reconstruction. Newly created report assembly/final inventory commands appear later in the live ledger than this report-building step.
