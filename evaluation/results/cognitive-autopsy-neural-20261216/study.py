"""Shared paths and unchanged historical receipt helpers for this dated study."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PREVIOUS = ROOT / "evaluation/results/cognitive-autopsy-neurosymbolic-20261216"
HISTORICAL = ROOT / "evaluation/results/timeline-generator-20261213"
PROFILE = HISTORICAL / "repair-01/native-load-profile.json"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HISTORICAL))

_COMMON = importlib.import_module("common")
EOS_IDS, REVISION = _COMMON.EOS_IDS, _COMMON.REVISION
digest, write = _COMMON.digest, _COMMON.write
GENERATION_REFERENCE = HISTORICAL / "repair-01/observed/outputs/batch-0/model.json"


def historical_replay():
    """Reuse exact token replay with this study's explicitly identified parser."""
    from tools.cognitive_autopsy_generation import parse_predictions

    spec = importlib.util.spec_from_file_location(
        "cognitive_autopsy_historical_replay", HISTORICAL / "evaluate-native-v2.py"
    )
    if spec is None or spec.loader is None:
        raise ValueError("historical replay helper is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.parse_predictions = parse_predictions
    return module
