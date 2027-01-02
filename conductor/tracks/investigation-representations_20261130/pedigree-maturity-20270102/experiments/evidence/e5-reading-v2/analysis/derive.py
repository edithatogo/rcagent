"""Tables and figure from frozen primary E5 results; no rescoring or adjudication."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import platform
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--study-root", type=Path, required=True)
parser.add_argument("--programme-experiments", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
root, programme, out = args.study_root.resolve(), args.programme_experiments.resolve(), args.output.resolve()
out.mkdir(parents=True, exist_ok=False)
sha = lambda data: hashlib.sha256(data).hexdigest()
read = lambda path: json.loads(path.read_text())
write = lambda name, data: (out / name).write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
primary_path = root / "primary/analysis.json"
primary, primary_freeze = read(primary_path), read(root / "primary-freeze.json")
assert sha(primary_path.read_bytes()) == primary_freeze["analysisSha256"]
asset_freeze = read(programme / "freeze-e5-assets-v2.json")
for name in ["e5/instrument-v2.json", "e5/allocation-v2.json"]:
    assert sha((programme / name).read_bytes()) == asset_freeze["methodFiles"][name]["sha256"]
instrument, allocation = read(programme / "e5/instrument-v2.json"), read(programme / "e5/allocation-v2.json")
coordinator_freeze, admission = read(root / "original/submissions-freeze.json"), read(root / "original/admission.json")
raw = {}
for item in coordinator_freeze["files"]:
    content = (root / "original" / item["path"]).read_bytes()
    assert len(content) == item["bytes"] and sha(content) == item["sha256"]
    prompt = (root / "original" / (item["readerId"] + "-dispatch-prompt.txt")).read_bytes()
    assert sha(prompt) == item["dispatchPromptSha256"]
    raw[item["readerId"]] = json.loads(content)
questions = {q["id"]: q for case in instrument["cases"] for q in case["questions"]}
cases = {case["id"]: case for case in instrument["cases"]}
modalities = ["image-only", "image-plus-reading", "canonical-text"]
records = primary["questionRecords"]
assert len(records) == 78 and len(questions) == 26 and len(cases) == 8
assert len({r["questionId"] for r in records if r["criticalQuestion"]}) == 17

def table(name, rows):
    with (out / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

modality_rows = []
for item in primary["modalitySummaries"]:
    subset = [r for r in records if r["modality"] == item["modality"]]
    counted = Counter(r["outcome"] for r in subset)
    assert len(subset) == item["plannedQuestions"] == 26
    assert all(counted[outcome] == number for outcome, number in item["counts"].items())
    modality_rows.append({"condition": item["modality"], "planned_questions": 26, **item["counts"], "exact_correct_fraction": item["exactCorrectFraction"], "critical_questions": item["criticalQuestionDenominator"], "critical_misreads": item["criticalMisreads"], "families_all_correct": sum(f["scores"][item["modality"]]["allCorrect"] for f in primary["familyScores"]), "families_planned": len(cases)})
table("modality-summary.csv", modality_rows)
reader_rows = []
for item in primary["readerSummaries"]:
    subset = [r for r in records if r["readerId"] == item["readerId"]]
    reader_rows.append({"reader_id": item["readerId"], "planned_questions": 26, **item["counts"], "exact_correct_fraction": item["exactCorrectFraction"], "critical_questions": item["criticalQuestionDenominator"], "critical_misreads": item["criticalMisreads"], **{m + "_questions": sum(r["modality"] == m for r in subset) for m in modalities}})
table("reader-summary.csv", reader_rows)
family_rows = []
for family in primary["familyScores"]:
    for modality in modalities:
        members = {r["readerId"] for r in records if r["caseId"] == family["caseId"] and r["modality"] == modality}
        assert len(members) == 1
        score = family["scores"][modality]
        family_rows.append({"case_id": family["caseId"], "authored_people": cases[family["caseId"]]["authoredPersonCount"], "condition": modality, "reader_id": next(iter(members)), "correct": score["correct"], "planned": score["planned"], "fraction": score["fraction"], "all_correct": score["allCorrect"]})
table("family-scores.csv", family_rows)
paired = [{"case_id": f["caseId"], "image_plus_reading_minus_image": f["pairedDifferenceImagePlusReadingMinusImage"], "canonical_minus_image": f["pairedDifferenceCanonicalMinusImage"]} for f in primary["familyScores"]]
table("paired-differences.csv", paired)
question_rows = []
for record in records:
    response = record["response"] or {}
    question_rows.append({"reader_id": record["readerId"], "case_id": record["caseId"], "question_id": record["questionId"], "question": questions[record["questionId"]]["prompt"], "condition": record["modality"], "expected_choice": record["expectedChoice"], "submitted_choice": response.get("choiceId"), "outcome": record["outcome"], "critical_question": record["criticalQuestion"], "critical_misread": record["criticalMisread"], "confidence": response.get("confidence"), "observation": response.get("observation")})
table("question-records.csv", question_rows)
concordance = []
for qid in questions:
    members = [r for r in records if r["questionId"] == qid]
    assert len(members) == 3 and {r["modality"] for r in members} == set(modalities)
    choices = [r["response"]["choiceId"] if r["response"] else None for r in members]
    concordance.append({"questionId": qid, "submittedChoices": {r["modality"]: r["response"]["choiceId"] if r["response"] else None for r in members}, "unanimousAcrossAssignedConditions": len(set(choices)) == 1})
write("choice-concordance.json", {"scope": "Descriptive concordance across assigned representations, not an inter-rater reliability statistic under identical input.", "questions": concordance})
compliance = []
for assigned in allocation["readers"]:
    rid, response = assigned["readerId"], raw[assigned["readerId"]]
    expected_order = [q["id"] for cid in assigned["caseOrder"] for q in cases[cid]["questions"]]
    expected_images = sorted(a["caseId"] + ".png" for a in assigned["assignments"] if a["modality"] != "canonical-text")
    declared_images = sorted(v["file"] for v in response["imageViewing"] if v["actuallyViewed"] is True)
    session_images = sorted(next(f["imageActivityReportedInSessionFinal"] for f in coordinator_freeze["files"] if f["readerId"] == rid))
    compliance.append({"readerId": rid, "returnedQuestionOrderMatchesAllocation": [a["questionId"] for a in response["answers"]] == expected_order, "expectedImageFiles": expected_images, "declaredSuccessfulImageFiles": declared_images, "coordinatorRecordedFinalAttestationFiles": session_images, "declaredAndFinalAttestedFilesMatchAssignment": expected_images == declared_images == session_images, "independentRawToolCallExportAvailable": False, "imageUseVerification": "Reader and session-final attestation; not independently verified raw tool-call evidence.", "independentBlindingAdherenceVerification": "Not available from an exportable activity trace; assignments and explicit instructions are retained."})
write("input-compliance.json", {"scope": "Post-primary documentary check; it does not change primary classifications or establish independent tool-call verification.", "readers": compliance, "coordinatorActivityEvidenceLimit": coordinator_freeze["activityEvidenceLimit"]})
write("reader-configurations.json", {"reportedReaderModels": [{"readerId": rid, "reportedModel": raw[rid]["model"]} for rid in sorted(raw)], "admissionConfiguration": admission["configuration"], "submissionFreezeConfiguration": coordinator_freeze["configuration"], "unknownFieldsPolicy": "Original null/unavailable/not_exposed values are preserved. No provider, backend revision, sampling parameter or reasoning configuration is inferred."})
confidence_count = sum(r["response"] is not None and r["response"].get("confidence") is not None for r in records)
summary = {"schemaVersion": 1, "primaryAnalysisSha256": sha(primary_path.read_bytes()), "sourceRevision": asset_freeze["sourceRevision"], "freshSessions": len(raw), "sharedExposedModelFamily": True, "families": len(cases), "uniqueQuestions": len(questions), "questionExposures": len(records), "uniqueCriticalQuestions": 17, "criticalQuestionExposures": sum(r["criticalQuestion"] for r in records), "exactCorrectExposures": sum(r["outcome"] == "correct" for r in records), "criticalMisreads": sum(r["criticalMisread"] for r in records), "modalitySummaries": primary["modalitySummaries"], "unanimousQuestionsAcrossAssignedConditions": sum(q["unanimousAcrossAssignedConditions"] for q in concordance), "questionChoiceDisagreements": sum(not q["unanimousAcrossAssignedConditions"] for q in concordance), "pairedFamilyDifferences": paired, "suppliedConfidenceValues": confidence_count, "confidenceAnalysis": "Not performed; no confidence values supplied." if confidence_count == 0 else "Exploratory only; no calibrated confidence claim.", "allReturnedQuestionOrdersMatch": all(c["returnedQuestionOrderMatchesAllocation"] for c in compliance), "allImageAttestationsMatchAssignedFiles": all(c["declaredAndFinalAttestedFilesMatchAssignment"] for c in compliance), "independentImageToolCallVerification": False, "interpretation": "Observed paired differences were zero; this small ceiling-limited instrument does not establish equivalence or general superiority.", "statistics": "Descriptive only; no population test, confidence interval or independence claim."}
write("summary.json", summary)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
matplotlib.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.hashsalt": "pedigree-e5-reading-v2", "svg.fonttype": "none"})
ordered_cases = list(cases)
by_cell = {(row["case_id"], row["condition"]): row for row in family_rows}
values = [[by_cell[(cid, modality)]["fraction"] for modality in modalities] for cid in ordered_cases]
fig, ax = plt.subplots(figsize=(10.8, 6.8))
ax.imshow(values, cmap=LinearSegmentedColormap.from_list("exact_choice", ["#fff5ec", "#d9eee8"]), vmin=0, vmax=1, aspect="auto")
ax.set_xticks(range(3), ["Annotated image\n(image-only)", "Image plus reading", "Canonical JSON"])
ax.xaxis.tick_top()
ax.set_yticks(range(len(ordered_cases)), [f"{cid}  ({cases[cid]['authoredPersonCount']} people; {len(cases[cid]['questions'])} questions)" for cid in ordered_cases])
ax.tick_params(axis="both", length=0, pad=12)
for row, cid in enumerate(ordered_cases):
    for column, modality in enumerate(modalities):
        item = by_cell[(cid, modality)]
        ax.text(column, row, f"{item['correct']}/{item['planned']}\n{item['reader_id']}", ha="center", va="center", fontsize=11, color="#18312d")
for line in [i - 0.5 for i in range(len(ordered_cases) + 1)]:
    ax.axhline(line, color="white", linewidth=2)
for line in [-0.5, 0.5, 1.5, 2.5]:
    ax.axvline(line, color="white", linewidth=2)
for spine in ax.spines.values():
    spine.set_visible(False)
fig.suptitle("Eight synthetic families: exact-choice scores by representation", x=0.02, y=0.98, ha="left", fontsize=14, fontweight="bold")
fig.text(0.02, 0.115, "Every condition: 26/26 exact choices; critical misreads 0/17. Observed paired differences: 0.", fontsize=10)
fig.text(0.02, 0.075, "Cells show correct/planned questions and the assigned fresh session. Sessions share the exposed model family.", fontsize=9, color="#384b48")
fig.text(0.02, 0.04, "Image use is reader-attested; independent raw tool-call export was unavailable. No equivalence or clinical-validity claim.", fontsize=9, color="#384b48")
fig.subplots_adjust(left=0.29, right=0.98, top=0.84, bottom=0.19)
fig.savefig(out / "family-score-matrix.png", dpi=240, metadata={"Software": "Frozen E5 result derivation"})
fig.savefig(out / "family-score-matrix.pdf", metadata={"Title": "Frozen E5 synthetic pedigree reading", "Creator": "Frozen E5 result derivation", "CreationDate": None, "ModDate": None})
fig.savefig(out / "family-score-matrix.svg", metadata={"Date": None, "Creator": "Frozen E5 result derivation"})
plt.close(fig)
svg_path = out / "family-score-matrix.svg"
svg_path.write_text("\n".join(line.rstrip() for line in svg_path.read_text().splitlines()) + "\n")
(out / "figure-caption.md").write_text("Eight prespecified original synthetic pedigree families were assigned once in each representation across three fresh sessions of the same exposed model family. Cells show exact correct choices divided by planned questions, with the assigned session identifier. All three representations reached the instrument ceiling; each had 26/26 exact choices and zero critical misreads among 17 prespecified critical questions. Observed paired family-score differences were zero. This small ceiling-limited instrument does not establish equivalence or general superiority. Annotated images retain production labels and legends. Image use is reader-attested; independent raw tool-call export was unavailable. No human or clinical-validation inference is intended.\n")
paths = [primary_path, root / "primary-freeze.json", root / "original/submissions-freeze.json", root / "original/admission.json", programme / "e5/instrument-v2.json", programme / "e5/allocation-v2.json", programme / "freeze-e5-assets-v2.json"]
inputs = {str(path.relative_to(root)) if path.is_relative_to(root) else str(path.relative_to(programme)): {"bytes": path.stat().st_size, "sha256": sha(path.read_bytes())} for path in paths}
outputs = {str(path.relative_to(out)): {"bytes": path.stat().st_size, "sha256": sha(path.read_bytes())} for path in sorted(out.iterdir()) if path.is_file()}
write("derivation-receipt.json", {"schemaVersion": 1, "completedAt": datetime.now(timezone.utc).isoformat(), "scriptSha256": sha(Path(__file__).read_bytes()), "scope": "Post-primary deterministic tables and figure; no primary outcome or denominator changed.", "inputs": inputs, "outputs": outputs, "runtime": {"python": platform.python_version(), "matplotlib": matplotlib.__version__}, "command": sys.argv})
print(json.dumps({"status": "completed", "questionRows": len(question_rows), "familyRows": len(family_rows), "modalityRows": len(modality_rows), "readerRows": len(reader_rows), "allReturnedQuestionOrdersMatch": summary["allReturnedQuestionOrdersMatch"], "unanimousQuestions": summary["unanimousQuestionsAcrossAssignedConditions"], "imageUseIndependentlyVerified": False}))
