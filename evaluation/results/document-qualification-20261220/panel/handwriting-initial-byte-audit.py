from pathlib import Path
from hashlib import sha256, sha1, md5
from collections import Counter
from itertools import combinations
import json, tarfile, zipfile
from PIL import Image

REPO=Path("/workspace/scratch/8cc474556c72/rcagent")
HERE=REPO/"evaluation/results/document-handwriting-iam-20261220"
def blob(raw):
    return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()
def verified(path,row):
    raw=path.read_bytes()
    assert len(raw)==row["bytes"],str(path)
    assert sha256(raw).hexdigest()==row["sha256"],str(path)
    if "git_blob_sha" in row:
        assert blob(raw)==row["git_blob_sha"],str(path)
    return raw
idx=json.loads((HERE/"pre-execution-index.json").read_bytes())
index_mismatches=[]
for row in idx["artifacts"]:
    try: verified(HERE/row["path"],row)
    except AssertionError: index_mismatches.append(row["path"])
plan_raw=(HERE/"plan.json").read_bytes()
assert sha256(plan_raw).hexdigest()=="516a2b4fa9a92550af45a44586708057410339bd922f82465c9bd5070b910335"
plan=json.loads(plan_raw)
plan_mismatches=[]
for row in plan["frozen_artifacts"]:
    try: verified(Path(row["path"]),row)
    except AssertionError: plan_mismatches.append(row["path"])
admission=json.loads((HERE/"metadata-admission.json").read_bytes())
source=Path("/tmp/rcagent-iam-source-20261220/ascii.tar").read_bytes()
assert len(source)==7802880
assert sha256(source).hexdigest()=="4366cb72830097d777fed90fa4d0fb73b90608684a7ca629dfc28b8229fd7855"
assert md5(source,usedforsecurity=False).hexdigest()=="67eb823a5204e5924481e15089adbbdd"
with tarfile.open("/tmp/rcagent-iam-source-20261220/ascii.tar") as tf:
    forms_raw=tf.extractfile("forms.txt").read()
    lines_raw=tf.extractfile("lines.txt").read()
assert forms_raw==(HERE/"metadata/forms.txt").read_bytes()
assert sha256(lines_raw).hexdigest()=="76b09da2ac25a12a70dc129e8a368a5906a5f458de3349df5a037a4064192da2"
forms={}
for body in forms_raw.decode().splitlines():
    if not body or body.startswith("#"): continue
    fields=body.split()
    assert len(fields)==8 and fields[0] not in forms
    forms[fields[0]]=fields[1]
lines={}
offset=0
for number,raw in enumerate(lines_raw.splitlines(keepends=True),1):
    body=raw.rstrip(b"\r\n")
    if body and not body.startswith(b"#"):
        fields=body.decode().split(maxsplit=8)
        assert len(fields)==9 and fields[0] not in lines
        name=fields[0]
        lines[name]={"form":name.rsplit("-",1)[0],"flag":fields[1],"xywh":list(map(int,fields[4:8])),"reference":fields[8].replace("|"," "),"start":offset,"end":offset+len(raw),"raw":raw,"line":number}
    offset+=len(raw)
assert len(forms)==1539 and len(lines)==13353
assert Counter(row["flag"] for row in lines.values())=={"ok":11344,"err":2009}
archive=HERE/"sources/largeWriterIndependentTextLineRecognitionTask.zip"
archive_raw=archive.read_bytes()
assert sha256(archive_raw).hexdigest()=="2c8b868d1b496fdae2358134c6be9e04b21f756d714d7209890ca90e762dfdc3"
assert md5(archive_raw,usedforsecurity=False).hexdigest()=="4803883ed7f52be3c9fa759f538baa94"
split_paths={"train":"trainset.txt","validation1":"validationset1.txt","validation2":"validationset2.txt","test":"testset.txt"}
groups={}
with zipfile.ZipFile(archive) as z:
    for split,name in split_paths.items():
        raw=z.read("largeWriterIndependentTextLineRecognitionTask/"+name)
        assert raw==(HERE/"metadata/official-splits"/name).read_bytes()
        ids=raw.decode().split()
        assert len(set(ids))==len(ids)
        parents={lines[i]["form"] for i in ids}
        writers={forms[p] for p in parents}
        references={lines[i]["reference"] for i in ids}
        counts={"lines":len(ids),"forms":len(parents),"writers":len(writers),"distinct_literal_reference_texts":len(references)}
        assert counts==admission["split_audit"]["splits"][split]
        groups[split]=(set(ids),parents,writers,references)
pairs=[]
for a,b in combinations(sorted(groups),2):
    overlaps=[len(x&y) for x,y in zip(groups[a],groups[b])]
    assert overlaps==[0,0,0,0]
    pairs.append({"left":a,"right":b,"line_form_writer_exact_text_overlaps":overlaps})
test_ids=groups["test"][0]
first_writers=sorted(groups["test"][2])[:8]
selected=[]
for writer in first_writers:
    eligible=[]
    for line in sorted(test_ids):
        row=lines[line]
        width,height=row["xywh"][2:]
        if forms[row["form"]]==writer and 0<width<=4096 and 0<height<=4096 and width*height<=4000000 and 0<len(row["reference"])<=4096:
            eligible.append(line)
    assert eligible
    selected.append(eligible[0])
assert selected==[r["line_id"] for r in admission["selected"]]==[r["line_id"] for r in plan["attempts"]]
retained_annotations=b""
png_rows=[]
acquisition=json.loads((HERE/"line-acquisition.json").read_bytes())
for announced,slot,png in zip(admission["selected"],plan["attempts"],acquisition["selected_pngs"]):
    line=slot["line_id"]; row=lines[line]
    assert announced["annotation_start_byte"]==row["start"]
    assert announced["annotation_end_byte"]==row["end"]
    assert announced["annotation_line_number"]==row["line"]
    assert announced["annotation_raw_utf8"].encode()==row["raw"]
    assert sha256(row["raw"]).hexdigest()==announced["annotation_sha256"]==slot["source_annotation_sha256"]
    assert row["reference"]==announced["reference_text"]
    ref=verified(Path(slot["reference"]["path"]),slot["reference"])
    assert ref==row["reference"].encode()
    assert len(ref.decode())==slot["reference_characters"]
    assert slot["writer_id"]==forms[row["form"]]==announced["writer_id"]
    assert slot["form_id"]==row["form"] and slot["word_segmentation_flag"]==row["flag"]
    raw=verified(Path(slot["input"]["path"]),slot["input"])
    assert sha256(raw).hexdigest()==png["sha256"]
    with Image.open(Path(slot["input"]["path"])) as image:
        dimensions=list(image.size);mode=image.mode
        assert image.format=="PNG" and image.n_frames==1
        image.verify()
    assert dimensions==slot["source_image_size"]==row["xywh"][2:]==[png["width"],png["height"]]
    retained_annotations+=row["raw"]
    png_rows.append({"line_id":line,"writer":slot["writer_id"],"bytes":len(raw),"size":dimensions,"mode":mode,"characters":len(ref.decode()),"segmentation":row["flag"]})
assert (HERE/"metadata/selected-line-annotations.txt").read_bytes()==retained_annotations
runtime=json.loads((REPO/"evaluation/results/document-modalities-20261220/runtime/identity.json").read_bytes())
for row in runtime["tesseract"]["artifacts"]: verified(Path(row["path"]),row)
assert sum(row["characters"] for row in png_rows)==368
print(json.dumps({"status":"passed","metadata_index_count":len(idx["artifacts"]),"index_mismatches":index_mismatches,"frozen_plan_artifacts":len(plan["frozen_artifacts"]),"plan_mismatches":plan_mismatches,"ascii_tar_bytes":len(source),"source_forms":len(forms),"source_lines":len(lines),"split_pairs":pairs,"pngs":png_rows,"tesseract_artifacts_verified":len(runtime["tesseract"]["artifacts"]),"reference_characters":368,"recognizer_execution_started_file_present":(HERE/"observed/execution-started.json").exists(),"limits":["Whole lines.tar streamed by author only; reviewer verifies retained selected PNGs and receipt, not a second 683MB archive download.","No OCR/model/downstream extraction was executed by this audit."]},indent=2))
