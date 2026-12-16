"""D3 task adapter over the unchanged, hash-pinned native generator worker.

Only the arm label and output parser are replaced. The historical model loader,
parameter profile, CPU/runtime checks, resource budgets and raw-token receipts
remain byte-for-byte unchanged. This script is run by the frozen document plan.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HISTORICAL = ROOT / "evaluation/results/timeline-generator-20261213"
SOURCE_PINS = {
    "common": (
        HISTORICAL / "common.py",
        "5b58b6eb52d83ce22fee35a7acea69e2a97f9a5cb56bd1b91eb1ceb88beef3d1",
    ),
    "experiment": (
        ROOT / "evaluation/results/granite-docling-500m-20261202/experiment.py",
        "63f9028c4a6054eef315d8c0560ef03fafad3c424d745819f481bf03537335e3",
    ),
    "cognitive_native_worker": (
        HISTORICAL / "worker-native-v2.py",
        "ec8c95662172beab10a2143ad27008744eaec0eb3547544bcc513f1d5fe29c47",
    ),
}
ACQUISITION_PIN = "42058dab1645ababf1db07265549e75ddbd18ce8d68f13fac4f16b9d2b5f2432"


def load_pinned(name):
    path, expected = SOURCE_PINS[name]
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("historical source identity changed")
    if name in sys.modules:
        raise ValueError("historical import name already occupied")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("historical source cannot be imported")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("nonfinite JSON value")


def read(path):
    raw = path.read_bytes()
    if len(raw) > 4_194_304:
        raise ValueError("prepared input exceeds byte bound")
    return json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, required=True)
    for name in (
        "inputs",
        "messages",
        "settings",
        "model",
        "acquisition",
        "native-profile",
        "output",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()

    # The historical filter is per-thread. Install it before any worker/model
    # threads exist so the memory watchdog and native workers inherit it.
    if len(list(Path("/proc/self/task").iterdir())) != 1:
        raise ValueError("network filter requires an initially single-threaded worker")
    experiment = load_pinned("experiment")
    network = experiment.deny_new_network_sockets()
    common = load_pinned("common")
    sys.path.insert(0, str(ROOT))
    from tools.cognitive_autopsy_generation import (
        ARM,
        NATIVE_PROFILE_SHA256,
        parse_predictions,
        validate_prepared_generation,
    )

    inputs, messages, settings = read(args.inputs), read(args.messages), read(args.settings)
    validate_prepared_generation(inputs, messages, settings)
    if not 0 <= args.batch < len(settings["batches"]):
        raise ValueError("batch outside frozen roster")
    if common.digest(args.native_profile) != NATIVE_PROFILE_SHA256:
        raise ValueError("native parameter profile changed")
    acquisition_source = HISTORICAL / "setup/acquisition.json"
    if common.digest(acquisition_source) != ACQUISITION_PIN:
        raise ValueError("historical artifact inventory changed")
    expected, acquired = read(acquisition_source), read(args.acquisition)
    identity = lambda value: [
        {key: row[key] for key in ("filename", "bytes", "sha256")} for row in value["artifacts"]
    ]
    if identity(acquired) != identity(expected) or any(
        acquired[key] != expected[key] for key in ("repo_id", "revision", "license")
    ):
        raise ValueError("model acquisition differs from pinned inventory")
    if set(path.name for path in args.model.iterdir()) != {
        row["filename"] for row in expected["artifacts"]
    }:
        raise ValueError("model directory has missing or unlisted artifacts")
    common.write(
        args.output.with_name(args.output.name + "-network.json"),
        {
            **network,
            "installed_before_worker_threads": True,
            "initial_kernel_thread_count": 1,
            "inherited_socket_fds": "supervisor closes non-standard descriptors; not a general inherited-FD sandbox",
        },
    )
    worker = load_pinned("cognitive_native_worker")
    worker.ARM = ARM
    worker.parse_predictions = parse_predictions
    worker.main()


if __name__ == "__main__":
    main()
