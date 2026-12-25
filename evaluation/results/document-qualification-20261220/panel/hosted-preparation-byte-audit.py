from pathlib import Path
from hashlib import sha256,sha1
import json
root=Path("/workspace/scratch/8cc474556c72/rcagent")
here=root/"evaluation/results/document-modalities-docling-20261220"
raw=(here/"artifact-index-reviewed.json").read_bytes()
assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()=="e7b7a1c6c2a56232db9dd939787e6abde562db28"
idx=json.loads(raw)
for row in idx["indexed_files"]:
    b=(root/row["path"]).read_bytes()
    assert len(b)==row["bytes"] and sha256(b).hexdigest()==row["sha256"],row["path"]
    assert sha1(b"blob "+str(len(b)).encode()+b"\0"+b,usedforsecurity=False).hexdigest()==row["git_blob_sha"],row["path"]
protocol=json.loads((here/"protocol.json").read_bytes())
for row in protocol["pins"]:
    b=(root/row["path"]).read_bytes()
    assert len(b)==row["bytes"] and sha256(b).hexdigest()==row["sha256"],row["path"]
probe=root/"evaluation/results/document-qualification-20261220/panel/test_hosted_capture_acceptance_probe.py"
b=probe.read_bytes()
assert sha1(b"blob "+str(len(b)).encode()+b"\0"+b,usedforsecurity=False).hexdigest()=="280280c3d8f772a0f3ab5d23854804b4363e48d0"
receipt=json.loads((here/"test-receipt-review-fixes.json").read_bytes())
assert receipt["validation"]["passed"]==54 and receipt["validation"]["failed"]==0
log=(here/"green-reviewed-tests.txt").read_text()
assert "54 passed in 4.43s" in log
static=(here/"reviewed-static-checks.txt").read_text()
assert "0 errors" in static
coverage=json.loads((here/"coverage-reviewed.json").read_bytes())
entry=coverage["files"]["evaluation/results/document-modalities-docling-20261220/hosted.py"]["summary"]
assert (entry["covered_lines"],entry["num_statements"],entry["covered_branches"],entry["num_branches"])==(289,292,85,88)
print(json.dumps({"status":"passed","index_git_blob":"e7b7a1c6c2a56232db9dd939787e6abde562db28","indexed_files_verified":len(idx["indexed_files"]),"frozen_protocol_pins_verified":len(protocol["pins"]),"independent_probe_unchanged":True,"author_combined_tests":54,"source_coverage":entry,"model_calls":0,"scope":"Retained-byte/log/static verification only; no model, dependency install or extraction."},indent=2))
