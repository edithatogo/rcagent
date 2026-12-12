"""Acquire the selected public training shard without replacing existing output."""
import datetime
import hashlib
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent / "doclaynet"
ROOT.mkdir(exist_ok=True)
URL = "https://huggingface.co/datasets/docling-project/DocLayNet-v1.2/resolve/0daf93102e2efce76c3e11a274a5e0d0969391d3/data/train-00060-of-00072.parquet"
EXPECTED_BYTES = 289954194
EXPECTED_SHA256 = "788fc9297237716dbd24ce7051e303a4f99fd14d11c17b84fdf930661630887e"
destination = ROOT / "train-00060-of-00072.parquet"
started = time.monotonic()
digest = hashlib.sha256()
count = 0
request = urllib.request.Request(URL, headers={"User-Agent": "rcagent-development-admission"})
with destination.open("xb") as output:
    with urllib.request.urlopen(request, timeout=45) as response:
        while True:
            chunk = response.read(4 * 1024 * 1024)
            if not chunk:
                break
            count += len(chunk)
            if count > EXPECTED_BYTES or time.monotonic() - started > 600:
                raise RuntimeError("bounded acquisition limit exceeded")
            digest.update(chunk)
            output.write(chunk)
            if count % (64 * 1024 * 1024) == 0:
                print(json.dumps({"bytes_received": count}), flush=True)
if count != EXPECTED_BYTES or digest.hexdigest() != EXPECTED_SHA256:
    raise RuntimeError("publisher payload identity mismatch; retained for diagnosis")
receipt = {
    "status": "publisher_payload_verified",
    "checked_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "source_url": URL,
    "bytes": count,
    "sha256": digest.hexdigest(),
    "elapsed_seconds": time.monotonic() - started,
    "split": "train",
    "clinical_timeline_gold": False,
    "reader_executed": False,
}
(ROOT / "acquisition.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps(receipt), flush=True)
