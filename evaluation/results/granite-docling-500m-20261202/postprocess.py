"""Separate, bounded upstream DocLang deserialization after the frozen producer exited."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path
import resource
import time
import traceback

from experiment import deny_new_network_sockets, digest_file

ROOT = Path(__file__).resolve().parent
RAW_SHA256 = "56fedbbea272891b397347a5d9d668d48b0f2ff342742265d852377ef96fa317"
REFERENCE_SHA256 = "dcae7c9c0a8b19f22d90a7f238d925e07255cfabbfa73639e5a5d29c3ab6f3e9"
OPTIONS = {"page_no": 1, "max_xml_bytes": 4096, "max_xml_depth": 16,
           "max_xml_elements": 128, "repair_unescaped_text": False}
OUTPUT_LIMIT = 65_536


def write_output(name: str, payload: bytes) -> dict:
    if len(payload) > OUTPUT_LIMIT:
        raise RuntimeError("postprocessing output budget exceeded")
    path = ROOT / "outputs" / name
    path.write_bytes(payload)
    return {"filename": name, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}


def main() -> None:
    started = time.perf_counter()
    failed = False
    receipt = {"schema": "scratch-granite-postprocessing-1.0", "inference_rerun": False,
               "model_loaded_or_executed": False, "inference_environment_modified": False,
               "source_pixel_alignment_admitted": False, "support_or_clinical_qualification": False}
    try:
        receipt["network"] = deny_new_network_sockets()
        resource.setrlimit(resource.RLIMIT_FSIZE, (OUTPUT_LIMIT, OUTPUT_LIMIT))
        frozen_path = ROOT / "receipts/post-preregistered-manifest.json"
        frozen_sha256 = digest_file(frozen_path)
        if frozen_sha256 != (ROOT / "receipts/post-preregistered-manifest.sha256").read_text().strip():
            raise RuntimeError("postprocessing preregistration changed")
        frozen = json.loads(frozen_path.read_text())
        for name, expected in frozen["script_sha256"].items():
            if digest_file(ROOT / name) != expected:
                raise RuntimeError("postprocessing script changed")
        for name, expected in frozen["versions"].items():
            if importlib.metadata.version(name) != expected:
                raise RuntimeError("postprocessing package version changed")
        if frozen["parser_options"] != OPTIONS:
            raise RuntimeError("postprocessing options changed")
        raw_path = ROOT / "outputs/raw-doclang.txt"
        if raw_path.stat().st_size > OPTIONS["max_xml_bytes"] or digest_file(raw_path) != RAW_SHA256:
            raise RuntimeError("raw output changed or over budget")
        raw = raw_path.read_text(encoding="utf-8")
        eos = "<|end_of_text|>"
        if not raw.endswith(eos):
            raise RuntimeError("expected terminal EOS token absent")
        doclang = raw.removesuffix(eos)
        receipt.update(preregistered_manifest_sha256=frozen_sha256, raw_sha256=RAW_SHA256,
                       parser_input_sha256=hashlib.sha256(doclang.encode()).hexdigest(),
                       transformation="remove exactly one terminal <|end_of_text|> token; no XML repair",
                       parser_options=OPTIONS)
        from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer
        tick = time.perf_counter()
        document = DocLangDocDeserializer().deserialize_str(doclang, **OPTIONS)
        receipt["deserialize_seconds"] = time.perf_counter() - tick
        texts = [item.text for item in document.texts]
        document_json = (json.dumps(document.export_to_dict(), indent=2, ensure_ascii=False) + "\n").encode()
        markdown = document.export_to_markdown().encode()
        receipt["outputs"] = [write_output("docling-document.json", document_json),
                              write_output("docling-markdown.md", markdown),
                              write_output("docling-texts.json", (json.dumps(texts, ensure_ascii=False) + "\n").encode())]
        receipt["parsed_page_sizes"] = {str(number): page.size.model_dump() for number, page in document.pages.items()}
        receipt["coordinate_scope"] = "upstream default DocLang coordinate frame only; not mapped or validated against source pixels"
        # The producer has exited. Only this separate postprocessing/evaluation step reads reference labels.
        reference_path = ROOT / "fixture/reference.json"
        if digest_file(reference_path) != REFERENCE_SHA256:
            raise RuntimeError("frozen reference changed")
        page = json.loads(reference_path.read_text())["pages"][0]
        expected_lines = page["expected_text"].split("\n")
        receipt["text_diagnostic"] = {
            "reference_sha256": REFERENCE_SHA256, "reference_read_after_producer_exit": True,
            "authored_document_families": 1, "paired_page_count": 1, "selected_page_number": 1,
            "expected_lines": expected_lines, "observed_text_items": texts,
            "exact_text_and_item_order_match": texts == expected_lines,
            "raw_literal_line_containment_and_order": all(line in raw for line in expected_lines)
                and [raw.index(line) for line in expected_lines] == sorted(raw.index(line) for line in expected_lines),
            "reference_authorship": "separate agent, correlated agent panel; not independent human or scientific gold",
            "layout_scored": False, "timeline_semantics_scored": False,
            "metric_scope": "descriptive check on one visible invented page; no population accuracy estimate"}
        receipt["status"] = "upstream_deserialization_completed"
    except Exception as exc:
        failed = True
        receipt.update(status="failed", error_type=type(exc).__name__, error=str(exc))
        traceback.print_exc()
    finally:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        receipt.update(wall_seconds=time.perf_counter() - started, peak_rss_bytes=usage.ru_maxrss * 1024,
                       cpu_user_seconds=usage.ru_utime, cpu_system_seconds=usage.ru_stime)
        (ROOT / "receipts/postprocess.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n")
        print(json.dumps({key: receipt.get(key) for key in ("status", "wall_seconds", "peak_rss_bytes", "error")}), flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
