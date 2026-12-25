"""Verify final modality publication inventory without executing experiment code."""
import hashlib, json
from pathlib import Path
base = Path("/workspace/scratch/8cc474556c72/rcagent/evaluation/results/document-modalities-20261220")
def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False).hexdigest()
index_path = base / "artifact-index.json"
index_raw = index_path.read_bytes()
assert blob(index_raw) == "853d1bb9a6dd5156a71ea915d62cbd348b58d399"
index = json.loads(index_raw)
assert len(index["artifacts"]) == index["artifact_count"] == 142
seen = set()
total = binary = 0
for row in index["artifacts"]:
    assert row["path"] not in seen
    seen.add(row["path"])
    path = base / row["path"]
    assert path.resolve().is_relative_to(base)
    raw = path.read_bytes()
    assert len(raw) == row["bytes"]
    assert hashlib.sha256(raw).hexdigest() == row["sha256"]
    assert blob(raw) == row["git_blob_sha"]
    total += len(raw)
    binary += row["binary"]
assert total == index["total_bytes"] == 1883677
readme_raw = (base / "README.md").read_bytes()
assert blob(readme_raw) == index["readme_blob"] == "78f95e5397a35cdb7668ca6166293433d04db23f"
assert hashlib.sha256(readme_raw).hexdigest() == "444c487050ef34e0790e3889d05a7a253481de37140e7b18b7f8ee413e20bd25"
summary = json.loads((base / "observed-v2/scored/summary.json").read_bytes())
execution = json.loads((base / "observed-v2/execution.json").read_bytes())
assert summary["errors"] == []
assert summary["frozen_artifacts_unchanged_after_scoring"]
assert execution["frozen_artifacts_unchanged_after_execution"]
assert summary["scoring_wall_seconds"] > summary["comparison_call_seconds"] > 0
print(json.dumps({
    "status":"passed",
    "index_git_blob":blob(index_raw),
    "indexed_artifacts":len(seen),
    "indexed_bytes":total,
    "binary_artifacts":binary,
    "readme_git_blob":blob(readme_raw),
    "extraction_calls_in_this_audit":0,
    "recognizer_calls_in_this_audit":0,
    "model_calls_in_this_audit":0,
    "whole_batch_wall_seconds":execution["whole_batch_wall_seconds"],
    "scoring_wall_seconds":summary["scoring_wall_seconds"],
    "comparison_call_seconds":summary["comparison_call_seconds"],
    "scoring_peak_self_rss_bytes":summary["scoring_peak_self_rss_bytes"]
}, indent=2))
