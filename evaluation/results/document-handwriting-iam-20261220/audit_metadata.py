"""Audit official IAM splits/lineage and freeze eight public research lines."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import re
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
ASCII_SHA = "4366cb72830097d777fed90fa4d0fb73b90608684a7ca629dfc28b8229fd7855"
SPLIT_SHA = "2c8b868d1b496fdae2358134c6be9e04b21f756d714d7209890ca90e762dfdc3"
SPLIT_NAMES = {"train": "trainset.txt", "validation1": "validationset1.txt",
               "validation2": "validationset2.txt", "test": "testset.txt"}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def identity(path: Path) -> dict:
    raw = path.read_bytes()
    return {"path": str(path), "bytes": len(raw), "sha256": sha(raw)}


def write(path: Path, raw: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(raw)


def audit_splits(splits: dict, lines: dict, forms: dict) -> dict:
    groups, counts = {}, {}
    for split, ids in splits.items():
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate line identity in split")
        form_ids, writers, texts = set(), set(), set()
        for line_id in ids:
            if line_id not in lines:
                raise ValueError("unknown line identity")
            parent = lines[line_id]["form_id"]
            if parent not in forms:
                raise ValueError("unknown form identity")
            form_ids.add(parent)
            writers.add(forms[parent])
            texts.add(lines[line_id]["reference_text"])
        groups[split] = (set(ids), form_ids, writers, texts)
        counts[split] = {"lines": len(ids), "forms": len(form_ids), "writers": len(writers),
                        "distinct_literal_reference_texts": len(texts)}
    pairs = []
    for left, right in itertools.combinations(sorted(groups), 2):
        overlap = [sorted(a & b) for a, b in zip(groups[left], groups[right], strict=True)]
        pairs.append({"left": left, "right": right,
            "line_overlap_count": len(overlap[0]), "line_overlap_ids": overlap[0],
            "form_overlap_count": len(overlap[1]), "form_overlap_ids": overlap[1],
            "writer_overlap_count": len(overlap[2]), "writer_overlap_ids": overlap[2],
            "reference_text_overlap_count": len(overlap[3]),
            "reference_text_overlap_sha256": [sha(text.encode()) for text in overlap[3]]})
    return {"splits": counts, "pairs": pairs,
        "disjoint_line_form_writer": all(not any(row[key] for key in
            ("line_overlap_count", "form_overlap_count", "writer_overlap_count")) for row in pairs),
        "reference_text_policy": "Exact label view only; bars replaced with ASCII spaces. This does not prove absence of shared passages with different line breaks."}


def eligible(row: dict) -> bool:
    return (0 < row["width"] <= 4096 and 0 < row["height"] <= 4096
            and row["width"] * row["height"] <= 4000000
            and 0 < len(row["reference_text"]) <= 4096)


def select_records(test_ids: list[str], lines: dict, forms: dict, count: int) -> list[dict]:
    writers = sorted({forms[lines[line]["form_id"]] for line in test_ids})
    if len(writers) < count:
        raise ValueError("not enough official test writers")
    selected = []
    for writer in writers[:count]:
        candidates = sorted(line for line in test_ids if forms[lines[line]["form_id"]] == writer)
        eligible_ids = [line for line in candidates if eligible(lines[line])]
        if not eligible_ids:
            raise ValueError("selected writer has no eligible line; do not replace writer")
        line = eligible_ids[0]
        selected.append({**lines[line], "line_id": line, "writer_id": writer,
            "official_test_candidate_lines": len(candidates), "eligible_candidate_lines": len(eligible_ids),
            "ineligible_candidate_ids": [line for line in candidates if line not in eligible_ids]})
    return selected


def parse_forms(raw: bytes) -> dict:
    forms = {}
    for raw_line in raw.splitlines():
        if not raw_line or raw_line.startswith(b"#"):
            continue
        parts = raw_line.decode("utf-8").split()
        if len(parts) != 8 or parts[0] in forms:
            raise ValueError("invalid/duplicate publisher form row")
        forms[parts[0]] = parts[1]
    return forms


def parse_lines(raw: bytes) -> dict:
    lines = {}
    offset = 0
    for number, raw_line in enumerate(raw.splitlines(keepends=True), 1):
        body = raw_line.rstrip(b"\r\n")
        if body and not body.startswith(b"#"):
            parts = body.decode("utf-8").split(maxsplit=8)
            if len(parts) != 9 or parts[0] in lines or parts[1] not in ("ok", "err"):
                raise ValueError("invalid/duplicate publisher line row")
            line_id = parts[0]
            if re.fullmatch(r"[a-z][0-9]{2}-[0-9]{3}[a-z]?-[0-9]{2}", line_id) is None:
                raise ValueError("unsupported publisher line ID")
            numbers = [int(value) for value in parts[2:8]]
            lines[line_id] = {"form_id": line_id.rsplit("-", 1)[0],
                "segmentation": parts[1], "graylevel": numbers[0], "components": numbers[1],
                "x": numbers[2], "y": numbers[3], "width": numbers[4], "height": numbers[5],
                "transcription": parts[8], "reference_text": parts[8].replace("|", " "),
                "annotation_line_number": number, "annotation_start_byte": offset,
                "annotation_end_byte": offset + len(raw_line),
                "annotation_raw_utf8": raw_line.decode("utf-8"), "annotation_sha256": sha(raw_line)}
        offset += len(raw_line)
    return lines


def main() -> None:
    destination = HERE / "metadata"
    destination.mkdir(exist_ok=False)
    (destination / "official-splits").mkdir()
    archive = Path("/tmp/rcagent-iam-source-20261220/ascii.tar")
    if sha(archive.read_bytes()) != ASCII_SHA:
        raise ValueError("official ASCII archive changed")
    members = {}
    with tarfile.open(archive, "r:") as source:
        if len(source.getmembers()) > 10:
            raise ValueError("unexpected ASCII inventory")
        for item in source.getmembers():
            if item.name in ("forms.txt", "lines.txt") and item.isfile():
                if item.size > 2 * 1024 * 1024 or item.name in members:
                    raise ValueError("unexpected ASCII member size or duplicate")
                members[item.name] = source.extractfile(item).read()
    if set(members) != {"forms.txt", "lines.txt"}:
        raise ValueError("required exact metadata members missing")
    write(destination / "forms.txt", members["forms.txt"])
    write(Path("/tmp/rcagent-iam-source-20261220/lines.txt"), members["lines.txt"])
    lines_header = b"".join(line for line in members["lines.txt"].splitlines(keepends=True) if line.startswith(b"#"))
    write(destination / "lines-format-header.txt", lines_header)
    forms, lines = parse_forms(members["forms.txt"]), parse_lines(members["lines.txt"])
    split_path = HERE / "sources/largeWriterIndependentTextLineRecognitionTask.zip"
    if sha(split_path.read_bytes()) != SPLIT_SHA:
        raise ValueError("official split archive changed")
    splits = {}
    split_members = []
    with zipfile.ZipFile(split_path) as source:
        for split, filename in SPLIT_NAMES.items():
            member = "largeWriterIndependentTextLineRecognitionTask/" + filename
            info = source.getinfo(member)
            if info.file_size > 131072:
                raise ValueError("oversized split member")
            raw = source.read(info)
            write(destination / "official-splits" / filename, raw)
            splits[split] = raw.decode("utf-8").splitlines()
            split_members.append({"split": split, "member": member, "bytes": len(raw), "sha256": sha(raw)})
    audited = audit_splits(splits, lines, forms)
    if not audited["disjoint_line_form_writer"]:
        raise ValueError("official task has line/form/writer overlap; stop admission")
    selected = select_records(splits["test"], lines, forms, 8)
    for row in selected:
        row["reference_sha256"] = sha(row["reference_text"].encode())
        row["expected_archive_member"] = row["line_id"].split("-", 1)[0] + "/" + row["form_id"] + "/" + row["line_id"] + ".png"
        row["exact_reference_matches_other_splits"] = {name: [line for line in ids if lines[line]["reference_text"] == row["reference_text"]]
            for name, ids in splits.items() if name != "test"}
        row["form_source_row"] = next(line.decode("utf-8") for line in members["forms.txt"].splitlines(keepends=True) if line.split(maxsplit=1)[0].decode("utf-8") == row["form_id"])
    write(destination / "selected-line-annotations.txt", "".join(row["annotation_raw_utf8"] for row in selected).encode())
    result = {"schema_version": "iam-eight-line-metadata-admission-1.0",
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(), "privacy_mode": "public-licensed-nonclinical-research",
        "dataset": "IAM Handwriting Database 3.0", "zenodo_record": 19003721, "zenodo_revision": 4,
        "license": "CC-BY-NC-4.0", "scope": "Noncommercial research, eight original publisher line images only; no commercial/product/data-pool admission.",
        "source_metadata": [{"archive": "ascii.tar", "archive_sha256": ASCII_SHA, "member": name, "bytes": len(raw), "sha256": sha(raw)}
                            for name, raw in members.items()],
        "split_archive_sha256": SPLIT_SHA, "split_members": split_members,
        "all_forms": len(forms), "all_lines": len(lines),
        "all_line_word_segmentation_states": dict(Counter(row["segmentation"] for row in lines.values())),
        "split_audit": audited, "selection_rule": "Sort official-test writer IDs from forms.txt; take the first eight writers, then each writer's lexicographically first eligible official-test line. Do not replace a writer lacking an eligible line. No output-driven choices.",
        "eligibility": "Nonempty exact label view <=4096 codepoints; annotated width/height <=4096 and <=4,000,000 pixels. Both ok/err word-segmentation flags remain eligible: publisher says whole-line transcription/extraction is unaffected by that word-segmentation flag.",
        "reference_convention": "Retain raw publisher annotation bytes/offsets; replace each literal | token delimiter with one ASCII space. No case/punctuation repair or post-OCR normalization.",
        "selected": selected, "selected_lines": len(selected),
        "selected_forms": len({row["form_id"] for row in selected}), "selected_writers": len({row["writer_id"] for row in selected}),
        "existing_pretrained_recognizer_training_membership": "unknown",
        "new_training_or_tuning": False, "unseen_data_claim": False,
        "source_parent_forms_acquired": False,
        "coordinate_scope": "Publisher line crop and annotation x/y/w/h retained; full parent form pixels are not acquired, so exact inverse pixel alignment is unproven.",
        "recognizer_calls": 0, "image_payload_admission": "pending complete official lines.tar digest and selected PNG verification; no recognition until independently reviewed run freeze."}
    write(HERE / "metadata-admission.json", (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode())
    print(json.dumps({"admission": identity(HERE / "metadata-admission.json"), "split_audit": audited,
        "selected": [{"id": row["line_id"], "writer": row["writer_id"], "form": row["form_id"], "segmentation": row["segmentation"],
                      "annotated_dimensions": [row["width"], row["height"]], "exact_text_other_splits": row["exact_reference_matches_other_splits"]}
                     for row in selected]}, indent=2))


if __name__ == "__main__":
    main()
