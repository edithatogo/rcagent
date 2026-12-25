from pathlib import Path
from hashlib import sha256,sha1
import json
root=Path("/workspace/scratch/8cc474556c72/rcagent")
here=root/"evaluation/results/document-modalities-docling-20261220/hosted-observation-20261220T130343Z"
idx=json.loads((here/"artifact-index.json").read_bytes())
assert len(idx["files"])==12
data={}
for row in idx["files"]:
    raw=(root/row["path"]).read_bytes()
    assert len(raw)==row["bytes"] and sha256(raw).hexdigest()==row["sha256"],row["path"]
    assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()==row["git_blob_sha"],row["path"]
    data[Path(row["path"]).name]=json.loads(raw)
assert sum(r["bytes"] for r in idx["files"])==181667
pr=data["pull-request.json"]
labels=data["label-events.json"]
runs=data["head-runs.json"]
registration=data["workflow-registration.json"]
summary=data["summary.json"]
assert pr["number"]==294 and pr["head"]["sha"]=="2271b4b21577985b4180c0a30b0ea6a877a529ee"
assert pr["head"]["repo"]["full_name"]=="edithatogo/rcagent"
assert pr["head"]["repo"]["private"] is False and pr["head"]["repo"]["fork"] is False
assert pr["head"]["ref"]=="codex/document-evidence-qualification-20261220"
assert pr["merge_commit_sha"]=="3ec350d725d79985878eda53a6dcd79bff1d57a7"
assert isinstance(labels,list)
selected=[e for e in labels if e["event"]=="labeled" and e.get("label",{}).get("name")=="document-modality-cpu-qualification"]
assert len(selected)==1 and selected[0]["id"]==40020620058
assert registration["id"]==461363159 and registration["state"]=="active"
assert registration["path"]==".github/workflows/document-modalities-docling.yml"
matching=[r for r in runs["workflow_runs"] if r["workflow_id"]==registration["id"]]
assert len(matching)==1 and matching[0]["id"]==50628358310
snapshots=[]
for i in (1,2):
    run,jobs,artifacts=(data[f"snapshot-{i}-{name}.json"] for name in ("run","jobs","artifacts"))
    assert run["id"]==50628358310 and run["head_sha"]==pr["head"]["sha"]
    assert run["event"]=="pull_request" and run["run_attempt"]==1
    assert run["status"]=="queued" and run["conclusion"] is None
    assert jobs["total_count"]==1 and len(jobs["jobs"])==1
    job=jobs["jobs"][0]
    assert job["id"]==156221320384 and job["status"]=="queued"
    assert job["runner_id"]==0 and job["runner_name"]=="" and job["steps"]==[]
    assert job["labels"]==["ubuntu-24.04"] and job["completed_at"] is None
    assert artifacts["total_count"]==0 and artifacts["artifacts"]==[]
    snapshots.append({"snapshot":i,"run_status":run["status"],"job_status":job["status"],"runner_id":job["runner_id"],"steps":len(job["steps"]),"artifacts":artifacts["total_count"],"run_created_at":run["created_at"],"run_started_at":run.get("run_started_at"),"job_started_at":job.get("started_at")})
error=json.dumps(data["job-log-fetch-unavailable.json"])
assert "404" in error and "BlobNotFound" in error
assert summary["execution"]["observed_model_invocations"]==0
assert summary["execution"]["actual_model_invocations"] is None
assert summary["execution"]["model_extraction_fidelity"] is None and summary["execution"]["latency_memory_throughput"] is None
assert summary["execution"]["planned_inference_slots"]==summary["execution"]["planned_strict_post_slots"]==8
print(json.dumps({"status":"passed","files":12,"bytes":181667,"matching_label_events":len(selected),"matching_workflow_runs":len(matching),"public_same_repo_task_head_bound":True,"snapshots":snapshots,"logs404_retained":True,"actual_model_invocations":None,"planned_inference_and_post_slots_pending":[8,8],"no_execution_or_platform_qualification":True},indent=2))
