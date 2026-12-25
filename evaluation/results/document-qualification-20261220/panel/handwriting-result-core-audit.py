from pathlib import Path
from hashlib import sha256, sha1
from dataclasses import asdict
from collections import Counter
import base64, json
from PIL import Image
from adapters.blood_gas_evidence.imaging import parse_tsv

root=Path("/workspace/scratch/8cc474556c72/rcagent")
here=root/"evaluation/results/document-handwriting-iam-20261220"
observed=here/"observed-v2"
pin="1af60df9306bfd9c99a7694927d998665342205eb89a6617c21d867c82cd8c4a"
def read(p): return json.loads(p.read_bytes())
def check(path,row):
    b=path.read_bytes()
    assert len(b)==row["bytes"] and sha256(b).hexdigest()==row["sha256"],str(path)
    if "git_blob_sha" in row:
        assert sha1(b"blob "+str(len(b)).encode()+b"\0"+b,usedforsecurity=False).hexdigest()==row["git_blob_sha"],str(path)
    return b
def distance(a,b):
    previous=list(range(len(b)+1))
    for i,left in enumerate(a,1):
        current=[i]
        for j,right in enumerate(b,1):
            current.append(min(current[j-1]+1,previous[j]+1,previous[j-1]+(left!=right)))
        previous=current
    return previous[-1]
plan_raw=(here/"plan-v2.json").read_bytes()
assert sha256(plan_raw).hexdigest()==pin
plan=json.loads(plan_raw)
for r in plan["frozen_artifacts"]: check(Path(r["path"]),r)
review_raw=(here/"pre-execution-review.json").read_bytes()
assert sha1(b"blob "+str(len(review_raw)).encode()+b"\0"+review_raw,usedforsecurity=False).hexdigest()=="e0d0e93e3a45e7780af58d520be708a4eccaeec2"
review=json.loads(review_raw)
assert review["decision"]=="accept_bounded_noncommercial_eight_line_run" and review["reviewed_plan_sha256"]==pin
started,finished=read(observed/"execution-started.json"),read(observed/"execution.json")
assert started["plan_sha256"]==finished["plan_sha256"]==pin
assert started["independent_review_sha256"]==sha256(review_raw).hexdigest()
summary=read(observed/"scored/summary.json")
assert summary["plan_sha256"]==pin and summary["planned_lines"]==8
assert {p.name for p in (observed/"capture").glob("*.result.json")}=={s["line_id"]+".result.json" for s in plan["attempts"]}
metrics=[]; completed=0; total_edits=0; measured_edits=0; measured_chars=0; recognised=0; lines_count=0; transforms_missing=[]
for ordinal,slot in enumerate(plan["attempts"]):
    name=slot["line_id"]; directory=Path(slot["output_directory"])
    start=read(observed/"capture"/(name+".started.json"))
    result=read(observed/"capture"/(name+".result.json"))
    assert start["ordinal"]==ordinal and start["line_id"]==result["line_id"]==name
    assert start["plan_sha256"]==result["plan_sha256"]==pin
    capture=result["capture"]
    assert result["execution_observed"] is True and capture["execution_observed"] is True
    assert capture["reaped"] is True and capture["cleanup_errors"]==[]
    assert capture["terminate_sent"] is False and capture["kill_sent"] is False
    for stream in ("stdout","stderr"):
        data=base64.b64decode(capture["raw_"+stream+"_base64"],validate=True)
        assert len(data)==capture[stream+"_bytes_observed"]==capture[stream+"_bytes_retained"]
        assert sha256(data).hexdigest()==capture[stream+"_retained_sha256"]==capture[stream+"_sha256"]
        assert capture[stream+"_complete"] is True and capture[stream+"_truncated"] is False
        assert len(data)<=slot["output_limit_bytes"]
    producer=read(directory/"receipt.json")
    assert json.loads(base64.b64decode(capture["raw_stdout_base64"]))==producer
    assert producer["mode"]=="ocr" and producer["input_sha256"]==slot["input"]["sha256"]
    assert producer["docling_vlm_calls"]==0 and producer["labels_read_by_producer"] is False
    assert producer["recognizer_execution_observed"] is True
    recognised+=1
    ref=check(Path(slot["reference"]["path"]),slot["reference"])
    assert len(ref.decode())==slot["reference_characters"]
    check(Path(slot["input"]["path"]),slot["input"])
    with Image.open(Path(slot["input"]["path"])) as image: source_size=list(image.size)
    processed=(directory/"ocr-evidence/processed.png").read_bytes()
    with Image.open(directory/"ocr-evidence/processed.png") as image:
        width,height=image.size;image.verify()
    tsv=(directory/"ocr-evidence/ocr.tsv").read_bytes()
    scored=read(observed/"scored"/(name+".json"))
    row_identity=next(r for r in summary["rows"] if Path(r["path"]).name==name+".json")
    check(observed/"scored"/(name+".json"),row_identity)
    assert scored["capture"]==capture and scored["producer"]==producer
    metric=scored["character_fidelity"]
    assert metric["reference_characters"]==len(ref.decode())
    assert metric["reference_sha256"]==sha256(ref).hexdigest()
    assert metric["normalisation"]=="none"
    assert metric["raw_exact"] is False
    if producer["status"]=="ocr_extraction_completed":
        assert capture["status"]=="process_captured" and capture["returncode"]==0 and capture["error"]=="none"
        assert result["disposition"]==scored["disposition"]=="captured" and scored["completed"] is True
        derived=check(directory/"ocr-text.txt",producer["output"])
        assert sha256(derived).hexdigest()==metric["derived_sha256"]
        observed_edits=distance(ref.decode(),derived.decode())
        assert observed_edits==metric["observed_character_edits"]==metric["all_slots_edits"]
        assert metric["measurement_status"]=="scored"
        extraction=producer["extraction"];geometry=producer["geometry"]
        assert read(directory/"lines.json")==extraction
        assert extraction["source_sha256"]==slot["input"]["sha256"]
        assert extraction["processed_sha256"]==sha256(processed).hexdigest()
        assert extraction["tsv_sha256"]==sha256(tsv).hexdigest()
        assert extraction["transcript_sha256"]==sha256(derived).hexdigest()
        parsed=parse_tsv(tsv.decode(),width=width,height=height)
        assert json.loads(json.dumps([asdict(row) for row in parsed]))==extraction["lines"]
        assert "\n".join(row.text for row in parsed).encode()==derived
        lines_count+=len(parsed)
        assert geometry["source_size"]==source_size
        assert geometry["processed_size"]==[width,height]
        assert geometry["deskew_rotation_degrees"]==extraction["rotation_degrees"]
        assert extraction["engine_version"]=="tesseract 5.5.0"
        assert extraction["ocr_configuration"]=="--oem 1 --psm 6 -l eng"
        assert extraction["preprocessing_version"]=="thermal-local-mean-1.0"
        assert geometry["source_pixel_alignment_verified"] is False
        completed+=1;measured_edits+=observed_edits;measured_chars+=len(ref.decode())
    else:
        assert producer["status"]=="failed" and producer["error"]=="OCR produced no usable text"
        assert capture["status"]=="capture_failed" and capture["returncode"]==1 and capture["error"]=="nonzero_exit"
        assert result["disposition"]==scored["disposition"]=="incomplete_or_failed" and scored["completed"] is False
        assert not (directory/"ocr-text.txt").exists() and not (directory/"lines.json").exists()
        assert metric["measurement_status"]=="unavailable" and metric["observed_character_edits"] is None
        assert metric["all_slots_edits"]==len(ref.decode()) and metric["derived_sha256"] is None
        assert "geometry" not in producer and "extraction" not in producer
        try: parse_tsv(tsv.decode(),width=width,height=height)
        except ValueError as exc: assert str(exc)=="OCR produced no usable text"
        else: raise AssertionError("failed TSV unexpectedly has usable text")
        transforms_missing.append(name)
        observed_edits=None
    total_edits+=metric["all_slots_edits"]
    assert 0<producer["existing_extract_image_call_seconds"]<producer["wall_seconds"]<capture["elapsed_seconds"]
    metrics.append({"line_id":name,"completed":scored["completed"],"reference_characters":len(ref.decode()),"observed_edits":observed_edits,"all_slots_edits":metric["all_slots_edits"],"source_size":source_size,"processed_size":[width,height],"declared_rotation":producer.get("geometry",{}).get("deskew_rotation_degrees"),"capture_seconds":capture["elapsed_seconds"],"producer_seconds":producer["wall_seconds"],"extract_seam_seconds":producer["existing_extract_image_call_seconds"],"self_rss":producer["peak_self_rss_bytes"],"child_rss":producer["peak_child_rss_bytes"]})
assert completed==summary["completed_producers"]==summary["scored_lines"]==6
assert recognised==summary["pretrained_recognizer_execution_observed"]==8
assert measured_edits==summary["observed_edits_on_scored_lines"]==124
assert measured_chars==summary["reference_characters_on_scored_lines"]==279
assert total_edits==summary["all_slots_edits_with_full_deletion_failure_penalty"]==213
assert sum(r["reference_characters"] for r in metrics)==summary["all_slots_reference_characters"]==368
assert summary["all_slots_character_error_rate"]==213/368
assert summary["exact_transcripts"]==0 and summary["execution_unknown_line_ids"]==[]
assert summary["synthetic_downstream_parser_calls"]==0 and summary["new_docling_vlm_calls"]==0
assert not (here/"observed/execution-started.json").exists()
runtime=read(root/"evaluation/results/document-modalities-20261220/runtime/identity.json")
for r in runtime["tesseract"]["artifacts"]:check(Path(r["path"]),r)
print(json.dumps({"status":"passed","complete_planned_lines":8,"completed_producers":completed,"recognizer_executions":recognised,"scored_characters":measured_chars,"observed_edits":measured_edits,"failure_equivalent_edits":total_edits-measured_edits,"all_slots_characters":368,"all_slots_edits":total_edits,"exact_transcripts":0,"parsed_retained_ocr_lines":lines_count,"failed_missing_transform_receipts":transforms_missing,"row_metrics":metrics,"batch_seconds":finished["batch_wall_seconds"],"scoring_seconds":summary["scoring_wall_seconds"],"all42_frozen_artifacts_unchanged":True,"all60_tesseract_artifacts_unchanged":True,"new_reviewer_ocr_model_calls":0,"existing_ocr_tsv_parser_only_reused":True},indent=2))
