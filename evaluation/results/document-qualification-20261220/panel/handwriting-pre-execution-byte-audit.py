from pathlib import Path
from hashlib import sha256,sha1
from copy import deepcopy
import json
root=Path("/workspace/scratch/8cc474556c72/rcagent")
here=root/"evaluation/results/document-handwriting-iam-20261220"
def identity(path):
    raw=path.read_bytes()
    return len(raw),sha256(raw).hexdigest(),sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()
def check(path,row):
    assert identity(path)==(row["bytes"],row["sha256"],row["git_blob_sha"]),str(path)
index_path=here/"pre-execution-v2-index.json"
if not index_path.exists():
    candidates=[p for p in here.glob("*index*.json") if identity(p)[2]=="9606f6944b372b070cb9afa9ab3320e2c6a5eeb7"]
    assert len(candidates)==1
    index_path=candidates[0]
assert identity(index_path)[2]=="9606f6944b372b070cb9afa9ab3320e2c6a5eeb7"
idx=json.loads(index_path.read_bytes())
assert len(idx["files"])==idx["file_count"]==58
for row in idx["files"]: check(root/row["path"],row)
old_path,new_path=here/"plan.json",here/"plan-v2.json"
assert identity(old_path)[1]=="516a2b4fa9a92550af45a44586708057410339bd922f82465c9bd5070b910335"
assert identity(new_path)[1]=="1af60df9306bfd9c99a7694927d998665342205eb89a6617c21d867c82cd8c4a"
assert identity(new_path)[2]=="c8ed5239a52d7c498945c29fd6bec4e8ddd29619"
old,new=json.loads(old_path.read_bytes()),json.loads(new_path.read_bytes())
for row in new["frozen_artifacts"]: check(Path(row["path"]),row)
def old_namespace(value):
    if isinstance(value,str): return value.replace("/observed-v2/","/observed/")
    if isinstance(value,list): return [old_namespace(v) for v in value]
    if isinstance(value,dict): return {k:old_namespace(v) for k,v in value.items()}
    return value
canonical=old_namespace(deepcopy(new))
canonical["frozen_at_utc"]=old["frozen_at_utc"]
canonical.pop("supersedes_unexecuted_plan")
for index in (0,1):
    canonical["frozen_artifacts"][index]=old["frozen_artifacts"][index]
assert canonical==old
runtime=json.loads((root/"evaluation/results/document-modalities-20261220/runtime/identity.json").read_bytes())
for row in runtime["tesseract"]["artifacts"]:
    n,h,_=identity(Path(row["path"]))
    assert (n,h)==(row["bytes"],row["sha256"])
assert not (here/"observed/execution-started.json").exists()
assert not (here/"observed-v2/execution-started.json").exists()
assert not list((here/"observed-v2/producer-output").iterdir())
assert identity(here/"review-superseded/public_run.py.txt")[2]=="acb4ee793e08741df9b16c25d6dc2d1bab49f2ca"
assert identity(here/"review-superseded/test_public_run.py.txt")[2]=="c31164125f6049455322c2f561b8f762408053f0"
print(json.dumps({"status":"passed","indexed_files_verified":58,"plan_artifacts_verified":len(new["frozen_artifacts"]),"tesseract_artifacts_verified":len(runtime["tesseract"]["artifacts"]),"plan_delta_only":["frozen time","source/test identities for I1 correction","observed to observed-v2 paths","superseded unexecuted plan declaration"],"eight_selected_inputs_and_reference_hashes_unchanged":True,"original_plan_source_tests_retained":True,"pretrained_calls_before_acceptance":0,"reference_characters":sum(s["reference_characters"] for s in new["attempts"]),"full_gate_qualification":False},indent=2))
