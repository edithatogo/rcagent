from pathlib import Path
from hashlib import sha256, sha1
import json
root = Path("/workspace/scratch/8cc474556c72/rcagent")
documents = json.loads(r'''[{"path":"conductor/research/cognitive-autopsy/component-datasets.json","bytes":84603,"sha256":"8fcd91e55ab0b5ef767375eb376a5a6b93791c6686886ceaa7decffb5b6c2555","git_blob_sha":"aa81fcfb53dafb9f1d0f1508f3e3b6fbb4598ecc"},{"path":"conductor/research/cognitive-autopsy/timeline-model-candidates.json","bytes":60248,"sha256":"6cbaa5b5a347344f3d284f09356b34cf8aa1b01e9bcd4ccad33f3ea3d0dbc3f0","git_blob_sha":"ace5e8ef77b6831640807ff570fa79dc2d622180"},{"path":"conductor/research/cognitive-autopsy/document-models.md","bytes":14581,"sha256":"9b513c7acd61abbc8a9cfdfc2d6ee839c86d4b821d6dabab79c88cac5ff4e5ca","git_blob_sha":"1587fdef23d623dbed218107814bfb2082d984d3"},{"path":"conductor/tracks/document-evidence_20261202/plan.md","bytes":11886,"sha256":"fd0f046cbdd8f5a9a4b568e9aa296d0bbcb76cd16255e07d230dc12fac90cadf","git_blob_sha":"98a613dbaaac739d7e30a223b208fea268f0cf50"},{"path":"conductor/tracks/document-evidence_20261202/index.md","bytes":3692,"sha256":"a2d7f257bf257495aeafc96235a668fdc179dfcac80c2b3a153d31e14f8f735c","git_blob_sha":"62c3cc77b898abce3ff1aaced7343ccfc8c4dc6d"},{"path":"conductor/tracks/document-evidence_20261202/metadata.json","bytes":15525,"sha256":"0093a199e333b4dcbcddb2c2905a9a3922a36a56e65ddece9545683ba4958944","git_blob_sha":"9cb17cd2fa37da0ed8ba50f4be782c66653d9475"},{"path":"conductor/reconciliation/20261220-document-evidence-qualification.md","bytes":22188,"sha256":"50fe09dfdb6722f0b320a68d65ca96462b925fa2ab890d438247046337f336d9","git_blob_sha":"e6aba47a9d926ff22983315e3575b13fc21e9341"},{"path":"evaluation/results/document-qualification-20261220/README.md","bytes":6752,"sha256":"4a1e0dba3220e674742ba6e4c2138f873234a0cf2ba579bf3f0288ca1c62558e","git_blob_sha":"a91b6528a7d280674e361c90ada5ec5cc86369fe"}]''')
core = json.loads(r'''[{"path":"tools/document_information_loss.py","parent":"3ced03637de9e5fdf7f7da1e77e68341f03f31b5","prospective":"3ced03637de9e5fdf7f7da1e77e68341f03f31b5","unchanged":true},{"path":"tests/test_document_information_loss.py","parent":"0f9a295ee63525913365ff343452300e737ebc16","prospective":"0f9a295ee63525913365ff343452300e737ebc16","unchanged":true},{"path":"tools/doclang_projection.py","parent":"69b76d252a1e33261cf730e2f84e4e6e3733372e","prospective":"69b76d252a1e33261cf730e2f84e4e6e3733372e","unchanged":true},{"path":"tests/test_doclang_table_projection.py","parent":"0e8e97f70aa0108c7a6cb9c8a702a4deb71facb2","prospective":"0e8e97f70aa0108c7a6cb9c8a702a4deb71facb2","unchanged":true},{"path":"uv.lock","parent":"5215122f2e2871878951a87d2c660a5ddd6a7e85","prospective":"5215122f2e2871878951a87d2c660a5ddd6a7e85","unchanged":true}]''')
def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw, usedforsecurity=False).hexdigest()
for row in documents:
    raw=(root/row["path"]).read_bytes()
    assert len(raw)==row["bytes"],row["path"]
    assert sha256(raw).hexdigest()==row["sha256"],row["path"]
    assert blob(raw)==row["git_blob_sha"],row["path"]
for row in core:
    assert row["unchanged"] and blob((root/row["path"]).read_bytes())==row["prospective"],row["path"]
datasets=json.loads((root/documents[0]["path"]).read_bytes())
models=json.loads((root/documents[1]["path"]).read_bytes())
metadata=json.loads((root/documents[5]["path"]).read_bytes())
assert len(datasets["datasets"])==30
assert len({r["dataset_id"] for r in datasets["datasets"]})==30
assert len(datasets["admitted_development_slices"])==4
assert datasets["admitted_dataset_ids"]==[] and datasets["qualified_capabilities"]==[]
assert datasets["raw_data_included"] is True and datasets["downloaded_dataset_count"]==4
assert "CC-BY-NC-4.0" in json.dumps(datasets["raw_data_scope"])
verification=metadata["verification"]
assert verification["model_runs"]==23 and "Observed" in verification["model_runs_unit"]
assert verification["real_cases_processed"]==verification["qualified_capabilities"]==0
assert verification["completed_work_packages"]==["DE01","DE02"]
assert verification["partial_work_packages"]==["DE03","DE04","DE06"]
inc=verification["current_increment"]
assert inc["new_pretrained_model_calls"]==16
assert inc["new_pretrained_call_breakdown"]["tesseract_synthetic_pages"]==8
assert inc["new_pretrained_call_breakdown"]["tesseract_public_iam_lines"]==8
assert inc["new_pretrained_call_breakdown"]["docling_500m_observed"]==0
assert inc["new_native_pdf_extractions"]==8 and inc["new_extraction_attempts_all_studies"]==24
assert inc["laptop_qualified"] is False and inc["free_public_cpu_runner_qualified"] is False
optional=inc["optional_free_public_cpu"]
assert optional["actual_model_invocations"] is None and optional["observed_model_calls"]==0
assert optional["observation_utc"]=="2026-12-20T13:03:43Z"
assert optional["observation_receipt_git_blob"]=="e788d1139a62b858487a7e55fd4e26764cf33a89"
assert optional["runtime_qualified"] is False
eng=verification["engineering_increment_20261220"]
assert eng["projection_combined_coverage_percent"]==99.07
assert eng["information_loss_combined_coverage_percent"]==97.55
assert "projection_branch_coverage_percent" not in eng and "information_loss_branch_coverage_percent" not in eng
assert eng["full_quality_gate_passed"] is False
print(json.dumps({"status":"passed","document_byte_identities_checked":len(documents),"unchanged_core_and_lock_blobs_checked":len(core),"dataset_candidates":30,"development_slices":4,"collection_admissions":0,"observed_cumulative_pretrained_calls":23,"new_observed_recognizer_calls":16,"new_extraction_attempts":24,"optional_actual_model_invocations":None,"clinical_qualified_capabilities":0,"full_gate_passed":False,"new_child_ocr_model_calls":0},indent=2))
