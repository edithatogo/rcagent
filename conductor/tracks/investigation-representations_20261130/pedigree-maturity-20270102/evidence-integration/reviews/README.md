# Independent PM-R04 review and timeout retention maintenance

The bounded review checked the adapter and all 213 original manifest entries. No material defect was found in completed attempt-3 or its stated limits. The original copied wrapper and all original receipts remain unchanged. The review found that a future subprocess timeout would preserve only the outer attempt failure, losing the partial command streams and per-command receipt.

`test_timeout_retention.py` executes a real Python child that prints to stdout and stderr and then sleeps. A test wrapper shortens only the subprocess time budget to 0.4 seconds. The original helper failed the retention check after the actual timeout; the amended helper passes nine checks and propagates the timeout after retaining partial output, the actual timeout interval, and an explicitly unknown final exit code. The child is stopped by `subprocess.run`; no paid provider or scientific reader is involved.

`timeout-red` and `timeout-green` retain separate observations. `review.json` binds the original and amended helper hashes. This is a prospective maintenance delta, not a replacement or rerun of attempt-3, and does not grant scientific or documentary reviewer authority.
