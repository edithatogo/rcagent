# Runtime and artifact preparation — 20 December 2026

The exact historical CPU runtime and the 11 admitted metadata/tokenizer files
were prepared locally. Native imports and a tokenizer round trip passed. No
weights were acquired locally, no model was instantiated, and no inference was
performed by this preparation lane. Actual model calls belong on the separately
frozen standard free public GitHub CPU runner.

The initial private temporary directory disappeared during a workspace outage.
The repository survived. Both the successful initial preparation facts and the
subsequent reinstall/reacquisition are retained in `environment-outage.json`.
The outage cause is unknown. It is not evidence of a model inference failure.

## Exact references

The dependency lock is reused by reference; this study does not duplicate or
modify it:

- `evaluation/results/cognitive-autopsy-neural-20261216/setup/requirements.lock`
  — SHA256 `e4e2ee1ab6491f7be8cca5d0e169b7516885b1843278ca23b5f73ea15bac5a62`.
- `evaluation/results/timeline-generator-20261213/setup/acquisition.json`
  — SHA256 `42058dab1645ababf1db07265549e75ddbd18ce8d68f13fac4f16b9d2b5f2432`.
- `evaluation/results/timeline-generator-20261213/repair-01/native-load-profile.json`
  — SHA256 `f0a9cf2e2686fee562de19a154eb074dc929070350a9d46ce607f08128568272`.

The model remains `Qwen/Qwen3.5-0.8B` at revision
`2fc06364715b967f1860aea9cf38778875588b17`. The Hugging Face connector and a fresh
revision-specific publisher API response confirmed public, ungated access and
Apache-2.0 licensing. The 12 admitted artifacts total **1,769,978,895 bytes**;
the single weight file is **1,746,942,600 bytes**. The metadata/tokenizer subset
totals **23,036,295 bytes**. The extra publisher `.gitattributes` file is not part
of the historical admitted inventory.

`runtime-inventory.json` records all 44 installed distributions and the nine
reviewed historical runtime source hashes. All match. It also records
`transformers/generation/logits_process.py`, SHA256
`5f8cbea6219b5be32994a1cedd96aba8a8f341b4d2df14a2df05fc48d3b89f5d`, for the new
structured decoder review. The important runtime versions remain Torch
`2.14.1+cpu`, Transformers `5.23.0`, Tokenizers `0.23.3`, Safetensors `0.8.0`,
and psutil `7.2.2`. The fixed Torch wheel requires the CPython 3.12 ABI; the
local preparation used Python 3.12.16 and uv 0.13.15.

## Public runner installation and acquisition

Run from the repository root after provisioning Python 3.12 and uv. Use one
private task directory and avoid persistent package/model caches:

```bash
TASK_RUNTIME_DIR="$(python -c 'import tempfile; print(tempfile.mkdtemp(prefix="rcagent-ca-runtime-"))')"
mkdir "$TASK_RUNTIME_DIR/tmp"
uv venv --python 3.12 "$TASK_RUNTIME_DIR/runtime"
TMPDIR="$TASK_RUNTIME_DIR/tmp" uv pip install \
  --python "$TASK_RUNTIME_DIR/runtime/bin/python" \
  --no-cache --require-hashes --only-binary :all: \
  -r evaluation/results/cognitive-autopsy-neural-20261216/setup/requirements.lock
"$TASK_RUNTIME_DIR/runtime/bin/python" \
  evaluation/results/cognitive-autopsy-structured-20261220/acquire.py \
  --output "$TASK_RUNTIME_DIR/acquisition"
```

The output directory must not already exist. Full acquisition produces exactly
the 12 admitted files under `model/` and a worker-compatible `acquisition.json`.
Adding `--metadata-only` acquires the 11 small files and produces an explicitly
scoped metadata-only `acquisition.json`; that subset cannot satisfy the native
worker's complete-model inventory check.

The helper has no external dependencies. It first checks the fixed historical
manifest hash, then checks fresh publisher identity, access, licence, file sizes,
Git blob identities and LFS identities. Every artifact uses its canonical
revision-pinned HTTPS URL, a 1 MiB read buffer, a running SHA256, an exact byte
cap, and a 900-second per-artifact budget. HTTP redirects to a non-HTTPS URL are
rejected. Files are written to `.partial` and renamed only after both size and
SHA256 pass. Each artifact gets one attempt. The helper neither retries nor
overwrites an existing target or partial file.

Before acquisition it requires space for the selected artifact set plus
256 MiB, and repeats the remaining-file check before each download. This disk
headroom check does not change the historical **4 GiB available-memory gate
before model loading**. The full weight-download path has not been exercised
locally. Network acquisition precedes the worker's socket-denial boundary;
actual worker imports, model loading and inference retain their separate gates.

## Evidence and its limits

| Receipt | What it establishes |
| --- | --- |
| `runtime-reference.json` | Unchanged dependency, model inventory and native-profile references. |
| `runtime-install.json`, `runtime-install.log` | Successful no-cache, hash-required, binary-only installation. The uv metadata-normalisation warning is retained. |
| `runtime-inventory.json` | Exact 44-distribution set and nine historical source hash matches. |
| `hf-public-metadata.json`, `publisher-api.json` | Public revision, access, licence and file inventory rechecks. |
| `tokenizer-acquisition.json`, `acquisition-events.jsonl` | All 11 small artifact sizes and SHA256s verified. This is not a complete-model acquisition receipt. |
| `native-import-preflight.json`, `native-import-preflight.log` | Initially single-threaded process, no inherited socket descriptors observed, historical new-socket denial probes passed, native classes imported and tokenizer round trip succeeded. |
| `acquisition-helper-checks.json` | Thirteen offline boundary checks passed on the repository helper, including a late-EOF deadline rejection. Transport calls were stubbed and artifact bytes were synthetic. |
| `acquisition-helper-checks-attempt-01.json` | Initial check-harness errors retained: a fixture/method naming collision and a mocked full-download check using actual scarce local disk. No acquisition-helper change was required. |
| `acquisition-review.json`, `acquisition-helper-checks-eof-budget-red.json` | Independent review found a late-EOF budget acceptance bug; the failing regression and verified fix are retained. |
| `environment-outage.json`, `resource-plan.json` | Initial successful preparation, transport interruption, loss of temporary files, and recovery. |
| `readiness.json` | Scope of local preparation and unchanged model-load memory threshold. |

The network metadata-only acquisition exercised a temporary copy of the helper
before its CLI was adapted to the repository's fixed manifest and `--output`
interface. The download and hash loop is unchanged. Independent review subsequently
added a final deadline check after EOF and before file promotion. The repository
helper was checked with synthetic streams, including that deadline regression,
full receipt compatibility and failure retention. The standard-library checker
is retained as `check_acquisition.py`; invoke it with a fresh `--work` directory
and a new `--output` receipt path. These checks establish acquisition and
preparation behaviour; they supply no new model predictions, case families,
benchmark results or clinical qualification.
