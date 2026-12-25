"""Synthetic attempt and source-binding checks for the optional native consumer."""

from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import cognitive_autopsy_rust4pm as adapter
from tools.evidence_core import fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet
from tools.json_shapes import JsonObject, is_array, require_object

FIXTURE = Path(__file__).parent / "fixtures" / "cognitive_autopsy_rust4pm_controls.json"
NATIVE_RESULT: JsonObject = {
    "cost": 0,
    "states_visited": 4,
    "moves": [
        {"SyncMove": {"transition": 0, "trace_event_index": 0, "label": "a"}},
        {"SyncMove": {"transition": 1, "trace_event_index": 1, "label": "b"}},
        {"ModelMove": {"transition": 5, "label": None}},
        {"SyncMove": {"transition": 7, "trace_event_index": 2, "label": "e"}},
    ],
}


def obj(value: object) -> JsonObject:
    return require_object(value, context="test object")


def fixture() -> tuple[JsonObject, JsonObject]:
    data: object = json.loads(FIXTURE.read_text())
    record = obj(data)
    return obj(record["case"]), obj(record["manifest"])


def run(case: JsonObject, manifest: JsonObject, *, states: int = 10_000) -> JsonObject:
    return adapter.align_synthetic_trace(
        case,
        manifest,
        expected_fingerprint=fingerprint(manifest),
        attempt_id="test-attempt",
        max_states=states,
    )


class FakeNative:
    """A unit-test double; never evidence of actual Rust execution."""

    def __init__(self, binary: Path) -> None:
        self.__version__ = "0.7.1"
        self.__variant__ = "default"
        self.__file__ = str(binary)
        self.calls: list[tuple[str, str, int, object]] = []
        self.result: object = json.dumps(NATIVE_RESULT)
        self.failure: Exception | None = None

    def call_binding(self, name: str, arguments: str, threads: int, progress: object) -> object:
        self.calls.append((name, arguments, threads, progress))
        if self.failure is not None:
            raise self.failure
        return self.result


@pytest.fixture
def native(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> FakeNative:
    binary = tmp_path / "native.so"
    binary.write_bytes(b"unit-test-double")
    fake = FakeNative(binary)
    monkeypatch.setattr(adapter, "NATIVE_SIZE", binary.stat().st_size)
    monkeypatch.setattr(adapter, "NATIVE_SHA256", sha256(binary.read_bytes()).hexdigest())

    def load_fake(_name: str) -> FakeNative:
        return fake

    monkeypatch.setattr(adapter, "import_module", load_fake)
    return fake


def test_binds_all_visible_evidence_and_only_sends_ordered_activities(native: FakeNative) -> None:
    case, manifest = fixture()
    original = deepcopy((case, manifest))
    report = run(case, manifest)
    assert report["status"] == "aligned"
    assert report["planned_trace_count"] == report["eligible_trace_count"] == 1
    assert report["engine_attempt_count"] == report["aligned_trace_count"] == 1
    assert report["native_result"] == NATIVE_RESULT
    projection = obj(report["source_projection"])
    assert projection["canonical_packet"] == assemble_decision_packet(case)
    assert obj(projection["alignment_projection"])["event_ids"] == ["e0", "e1", "e2"]
    assert (case, manifest) == original
    assert len(native.calls) == 1
    name, raw, threads, progress = native.calls[0]
    request = obj(json.loads(raw))
    assert name == "process_mining::align_trace"
    assert request["trace"] == ["a", "b", "e"]
    assert request["net"] == adapter.synthetic_reference()
    assert set(request) == {"net", "trace", "options"}
    assert threads == 1
    assert progress is None
    assert "trace-case" not in raw
    assert "reviewer" not in raw
    assert obj(request["options"]) == {
        "cost_fn": {
            "model_move_cost": 1,
            "log_move_cost": 1,
            "sync_move_cost": 0,
            "silent_move_cost": 0,
        },
        "max_states": 10_000,
        "max_memory_mib": 16,
        "retry_out_of_memory": False,
    }
    assert report["receipt_fingerprint"] == fingerprint(
        {k: v for k, v in report.items() if k != "receipt_fingerprint"}
    )
    assert report["model_fingerprint"] == fingerprint(adapter.synthetic_reference())
    assert report["clinical_qualification"] == "none"
    assert report["uncertain_conformance_assessed"] is False


def test_reference_is_copied_and_matches_published_handmade_topology() -> None:
    model = adapter.synthetic_reference()
    assert model["initial_marking"] == {"0": 1}
    assert model["final_marking"] == {"4": 1}
    transitions = model["transitions"]
    assert is_array(transitions)
    assert [(obj(t)["name"], obj(t)["label"]) for t in transitions] == [
        ("ta", "a"),
        ("tb", "b"),
        ("tc", "c"),
        ("skip1", None),
        ("td", "d"),
        ("skip2", None),
        ("loop", None),
        ("te", "e"),
    ]
    assert obj(transitions[6])["inputs"] == [[3, 1]]
    assert obj(transitions[6])["outputs"] == [[1, 1]]
    model["places"] = []
    assert adapter.synthetic_reference()["places"] != []


def test_unresolved_order_retains_attempt_without_native_call(native: FakeNative) -> None:
    case, _ = fixture()
    obj(case["timeline"])["relations"] = []
    manifest = fresh_manifest(case)
    report = run(case, manifest)
    assert report["status"] == "unsupported_projection"
    assert report["planned_trace_count"] == 1
    assert report["eligible_trace_count"] == report["engine_attempt_count"] == 0
    assert report["native_result"] is None
    assert obj(report["source_projection"])["reason_codes"] == ["unresolved_order"]
    assert not native.calls


def fresh_manifest(case: JsonObject) -> JsonObject:
    packet = assemble_decision_packet(case)
    events = packet["events"]
    return {
        "schema_version": "cognitive-autopsy-trace-projection-1.0",
        "data_class": "caller-declared-synthetic-only",
        "root_family_id": "trace-family",
        "source_view_fingerprint": packet["view_fingerprint"],
        "annotations": [
            {
                "event_id": e["event_id"],
                "event_binding_id": e["binding_id"],
                "occurrence": "asserted_occurrence",
                "candidate_activities": [{"e0": "a", "e1": "b", "e2": "e"}[e["event_id"]]],
            }
            for e in events
        ],
    }


def test_unavailable_sources_do_not_become_empty_perfect_alignment(native: FakeNative) -> None:
    case, _ = fixture()
    entitlements = case["entitlements"]
    assert is_array(entitlements)
    for row in entitlements:
        obj(row)["first_available_utc"] = None
    report = run(case, fresh_manifest(case))
    assert report["status"] == "unsupported_projection"
    assert obj(report["source_projection"])["reason_codes"] == ["empty_visible_trace"]
    assert report["planned_trace_count"] == 1
    assert report["engine_attempt_count"] == report["aligned_trace_count"] == 0
    assert not native.calls


def test_stale_binding_is_opaque_and_keeps_planned_denominator(native: FakeNative) -> None:
    case, manifest = fixture()
    frozen = fingerprint(manifest)
    manifest["source_view_fingerprint"] = "PRIVATE_SENTINEL"
    report = adapter.align_synthetic_trace(
        case, manifest, expected_fingerprint=frozen, attempt_id="invalid-binding"
    )
    assert report["status"] == "invalid_input"
    assert report["source_projection"] is None
    assert report["planned_trace_count"] == 1
    assert report["engine_attempt_count"] == 0
    assert "PRIVATE_SENTINEL" not in json.dumps(report)
    assert not native.calls


@pytest.mark.parametrize("states", [True, 0, -1, 10_001, "100"])
def test_resource_profile_rejects_unbounded_or_wrong_limits(states: object) -> None:
    case, manifest = fixture()
    with pytest.raises(ValueError, match=r"^invalid synthetic alignment attempt$"):
        adapter.align_synthetic_trace(
            case,
            manifest,
            expected_fingerprint=fingerprint(manifest),
            attempt_id="bad-limits",
            max_states=states,
        )


@pytest.mark.parametrize("identifier", ["", "x" * 129, 42])
def test_attempt_identity_must_be_bounded(identifier: object) -> None:
    case, manifest = fixture()
    with pytest.raises(ValueError, match=r"^invalid synthetic alignment attempt$"):
        adapter.align_synthetic_trace(
            case, manifest, expected_fingerprint=fingerprint(manifest), attempt_id=identifier
        )


def test_missing_runtime_keeps_eligible_slot(
    native: FakeNative, monkeypatch: pytest.MonkeyPatch
) -> None:
    def absent(_name: str) -> object:
        raise ModuleNotFoundError("PRIVATE_SENTINEL")

    monkeypatch.setattr(adapter, "import_module", absent)
    case, manifest = fixture()
    report = run(case, manifest)
    assert report["status"] == "runtime_unavailable"
    assert report["planned_trace_count"] == report["eligible_trace_count"] == 1
    assert report["engine_attempt_count"] == report["aligned_trace_count"] == 0
    assert "PRIVATE_SENTINEL" not in json.dumps(report)
    assert not native.calls


@pytest.mark.parametrize("failure", ["version", "variant", "binary", "size", "path", "call"])
def test_mismatched_runtime_never_calls(
    failure: str, native: FakeNative, monkeypatch: pytest.MonkeyPatch
) -> None:
    if failure == "version":
        native.__version__ = "0.7.0"
    elif failure == "variant":
        native.__variant__ = "full"
    elif failure == "binary":
        monkeypatch.setattr(adapter, "NATIVE_SHA256", "0" * 64)
    elif failure == "size":
        monkeypatch.setattr(adapter, "NATIVE_SIZE", 1)
    elif failure == "path":
        native.__file__ = "/missing/PRIVATE_SENTINEL"
    else:

        def broken(_name: str) -> SimpleNamespace:
            return SimpleNamespace(
                __version__="0.7.1",
                __variant__="default",
                __file__=native.__file__,
                call_binding=None,
            )

        monkeypatch.setattr(adapter, "import_module", broken)
    case, manifest = fixture()
    report = run(case, manifest)
    assert report["status"] == "runtime_mismatch"
    assert report["engine_attempt_count"] == 0
    assert "PRIVATE_SENTINEL" not in json.dumps(report)
    assert not native.calls


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (TypeError("SearchError(LimitReached)"), "resource_limit"),
        (TypeError("SearchError(MemoryLimitReached)"), "resource_limit"),
        (RuntimeError("PRIVATE_SENTINEL"), "engine_error"),
    ],
)
def test_native_failures_stay_in_denominator(
    error: Exception, status: str, native: FakeNative
) -> None:
    native.failure = error
    case, manifest = fixture()
    report = run(case, manifest)
    assert report["status"] == status
    assert report["planned_trace_count"] == report["engine_attempt_count"] == 1
    assert report["aligned_trace_count"] == 0
    assert report["native_result"] is None
    assert "PRIVATE_SENTINEL" not in json.dumps(report)


@pytest.mark.parametrize(
    "bad_result",
    [
        None,
        "not-json",
        "x" * 65_537,
        "[]",
        '{"cost":true,"states_visited":4,"moves":[]}',
        '{"cost":-1,"states_visited":4,"moves":[]}',
        '{"cost":0,"states_visited":-1,"moves":[]}',
        '{"cost":0,"states_visited":4,"moves":[]}',
        '{"cost":0,"states_visited":4,"moves":{},"extra":"PRIVATE_SENTINEL"}',
    ],
)
def test_malformed_native_results_are_not_success(bad_result: object, native: FakeNative) -> None:
    native.result = bad_result
    case, manifest = fixture()
    report = run(case, manifest)
    assert report["status"] == "invalid_engine_result"
    assert report["engine_attempt_count"] == 1
    assert report["aligned_trace_count"] == 0
    assert report["native_result"] is None
    assert "PRIVATE_SENTINEL" not in json.dumps(report)


@pytest.mark.parametrize("field", ["index", "label", "transition", "move", "cost"])
def test_result_witness_must_bind_each_trace_position(field: str, native: FakeNative) -> None:
    changed = deepcopy(NATIVE_RESULT)
    moves = changed["moves"]
    assert is_array(moves)
    first = obj(obj(moves[0])["SyncMove"])
    if field == "index":
        first["trace_event_index"] = 1
    elif field == "label":
        first["label"] = "wrong"
    elif field == "transition":
        first["transition"] = 7
    elif field == "move":
        moves[0] = {"UnknownMove": {}}
    else:
        changed["cost"] = 5
    native.result = json.dumps(changed)
    case, manifest = fixture()
    assert run(case, manifest)["status"] == "invalid_engine_result"


def test_positive_cost_is_deviation_from_this_model_only(native: FakeNative) -> None:
    case, manifest = fixture()
    annotations = manifest["annotations"]
    assert is_array(annotations)
    obj(annotations[1])["candidate_activities"] = ["z"]
    native.result = json.dumps(
        {
            "cost": 1,
            "states_visited": 4,
            "moves": [
                {"SyncMove": {"transition": 0, "trace_event_index": 0, "label": "a"}},
                {"LogMove": {"trace_event_index": 1}},
                {"ModelMove": {"transition": 3}},
                {"ModelMove": {"transition": 5}},
                {"SyncMove": {"transition": 7, "trace_event_index": 2, "label": "e"}},
            ],
        }
    )
    report = run(case, manifest)
    assert report["status"] == "aligned"
    assert obj(report["native_result"])["cost"] == 1
    assert report["clinical_qualification"] == "none"
    assert report["normative_model_admitted"] is False
