"""Check the unchanged archived synthetic export against earlier literal references."""

from __future__ import annotations

import json
import platform
import sys
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def main() -> None:
    from tools.doclang_projection import project_doclang_page

    reference_path = ROOT / "tests/fixtures/doclang-projection.json"
    reference = json.loads(reference_path.read_bytes())
    result = project_doclang_page(
        (ROOT / "tests/fixtures/native-document/source.pdf").read_bytes(),
        (ROOT / "tests/fixtures/native-document/input-page-1.png").read_bytes(),
        (
            ROOT / "evaluation/results/granite-docling-500m-20261202/outputs/docling-document.json"
        ).read_bytes(),
        profile=reference["profile"],
        expected_profile_fingerprint="sha256:c9a8039488fc13be98faadd19bca6021a260a3c55e9c9a852f408dcb610d524d",
    )
    observations = {
        "text": result["derived_text"] == reference["expected_text"],
        "boxes": [item["source_bbox"] for item in result["items_in_body_order"]]
        == reference["expected_boxes"],
        "spans": [[item["start_byte"], item["end_byte"]] for item in result["items_in_body_order"]]
        == reference["expected_spans"],
        "order": [item["source_ref"] for item in result["items_in_body_order"]]
        == reference["expected_order"],
    }
    receipt = {
        "schema_version": "archived-doclang-projection-replay-1.0",
        "executed_at_utc": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "reference_frozen_commit": "cc676f31107ec2db6808410e05774052bbca6193",
        "reference_sha256": sha256(reference_path.read_bytes()).hexdigest(),
        "source_sha256": {
            relative: sha256((ROOT / relative).read_bytes()).hexdigest()
            for relative in (
                "tools/doclang_projection.py",
                "tools/document_grounding.py",
                "tools/evidence_core.py",
                "tools/json_shapes.py",
                "evaluation/results/doclang-projection-20261213/replay.py",
            )
        },
        "literal_reference_comparisons": observations,
        "result": result,
        "new_model_runs": 0,
        "historical_experiment_modified": False,
        "accuracy_or_clinical_qualification": False,
    }
    print(json.dumps(receipt, indent=2, sort_keys=True))
    if not all(observations.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
