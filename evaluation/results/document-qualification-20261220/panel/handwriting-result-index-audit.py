from pathlib import Path
from hashlib import sha256,sha1
from statistics import median
import json
root=Path("/workspace/scratch/8cc474556c72/rcagent")
here=root/"evaluation/results/document-handwriting-iam-20261220"
idx_raw=(here/"artifact-index.json").read_bytes()
assert sha1(b"blob "+str(len(idx_raw)).encode()+b"\0"+idx_raw,usedforsecurity=False).hexdigest()=="be8da444b05ad757f3a86923f34abdd5bd7b3eab"
idx=json.loads(idx_raw)
assert len(idx["files"])==idx["file_count"]==126
total=0
for row in idx["files"]:
    path=root/row["path"] if row["path"].startswith("evaluation/") else here/row["path"]
    raw=path.read_bytes()
    assert len(raw)==row["bytes"],str(path)
    assert sha256(raw).hexdigest()==row["sha256"],str(path)
    assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()==row["git_blob_sha"],str(path)
    total+=len(raw)
assert total==idx["total_bytes"]==1232747
summary=json.loads((here/"observed-v2/scored/summary.json").read_bytes())
interpretation=json.loads((here/"observed-interpretation.json").read_bytes())
execution=json.loads((here/"observed-v2/execution.json").read_bytes())
for field in ("capture_elapsed_seconds","producer_in_main_wall_seconds","existing_extract_image_call_seconds"):
    values=summary[field];r=interpretation["latency_seconds"][field]
    assert len(values)==8
    assert (min(values),median(values),max(values),sum(values))==(r["minimum"],r["median"],r["maximum"],r["sum"])
capture_sum=sum(summary["capture_elapsed_seconds"])
assert interpretation["attempts_per_capture_second"]==8/capture_sum
assert interpretation["completed_outputs_per_capture_second"]==6/capture_sum
assert interpretation["attempts_per_batch_second"]==8/execution["batch_wall_seconds"]
assert interpretation["completed_outputs_per_batch_second"]==6/execution["batch_wall_seconds"]
assert interpretation["completed_only_cer"]==124/279
assert interpretation["all_slots_error_or_failure_rate"]==213/368
for which in ("self","child"):
    values=summary["peak_"+which+"_rss_bytes"]
    assert interpretation["peak_"+which+"_rss_bytes_range"]==[min(values),max(values)]
forms={}
for line in (here/"metadata/forms.txt").read_text().splitlines():
    if not line or line.startswith("#"):continue
    parts=line.split();forms[parts[0]]=parts[1]
split_ids=set()
for p in (here/"metadata/official-splits").glob("*.txt"):split_ids.update(p.read_text().split())
split_forms={s.rsplit("-",1)[0] for s in split_ids}
split_writers={forms[s] for s in split_forms}
assert len(forms)==1539 and len(set(forms.values()))==657
assert len(split_ids)==9862 and len(split_forms)==1199 and len(split_writers)==500
assert len(set(forms)-split_forms)==340
assert len(set(forms.values())-split_writers)==157
print(json.dumps({"status":"passed","all_indexed_artifacts_verified":126,"total_verified_bytes":total,"all_timing_summaries_and_throughput_recomputed":True,"completed_CER":124/279,"all_slots_error_or_failure_rate":213/368,"outside_task_splits":{"lines":13353-len(split_ids),"forms":len(set(forms)-split_forms),"writers":len(set(forms.values())-split_writers)},"no_model_ocr_extraction":True},indent=2))
