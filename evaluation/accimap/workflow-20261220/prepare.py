"""Rebuild the four authored synthetic scenarios and exact Track 18 examples.

Run from the repository root: python evaluation/accimap/workflow-20261220/prepare.py.
These are related development scenarios, not independent clinical cases.
"""

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from tools.accimap import connect_admitted_outputs, render_investigation_mermaid, validate_accimap
from tools.evidence_core import fingerprint
from tools.faw08_d1_extraction import extract_case
from tools.faw09_d2_timeline import assemble_timeline
from tools.json_shapes import JsonObject, is_array, object_rows, require_object

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent


def rebind(graph: JsonObject, record: JsonObject) -> None:
    graph["record_binding"] = {
        "case_id": record["case_id"],
        "version": record["version"],
        "fingerprint": fingerprint(record),
    }
    graph["review"] = None


def changed_source(record: JsonObject, name: str, text: str) -> None:
    next(row for row in object_rows(record["sources"]) if row["source_id"] == "source-" + name)[
        "fingerprint"
    ] = fingerprint(text)
    evidence = next(
        row for row in object_rows(record["evidence"]) if row["evidence_id"] == "evidence-" + name
    )
    evidence["content"], evidence["fingerprint"] = text, fingerprint(text)
    next(
        row
        for row in object_rows(record["statements"])
        if row["statement_id"] == "statement-" + name
    )["text"] = text


def build() -> tuple[JsonObject, JsonObject]:
    graph_value: object = json.loads((ROOT / "tests/fixtures/accimap/graph.json").read_text())
    record_value: object = json.loads((ROOT / "tests/fixtures/accimap/record.json").read_text())
    graph = require_object(graph_value, context="graph")
    record = require_object(record_value, context="record")
    if errors := validate_accimap(graph, record):
        raise ValueError(errors)
    scenarios: list[JsonObject] = [
        {
            "scenario_id": "conflicting-accounts",
            "purpose": "Retain both availability accounts, contested contribution, unassigned placement and unsupported direct pathway.",
            "graph": deepcopy(graph),
            "record": deepcopy(record),
        }
    ]
    # The fully placed healthcare example is a separate authored placement decision.
    healthcare = deepcopy(graph)
    context = next(
        row for row in object_rows(healthcare["nodes"]) if row["node_id"] == "node-context"
    )
    context["level_id"] = "environment"
    context["placement_rationale"] = (
        "Authored display scenario: the timing-reference mechanism is assigned to the technical environment; the missing timing evidence remains unresolved."
    )
    healthcare_gaps = healthcare["gaps"]
    if not is_array(healthcare_gaps):
        raise ValueError("healthcare gaps must be an array")
    healthcare_gaps[1] = "The timing-reference factor remains unconnected to an outcome."
    rebind(healthcare, record)

    original, original_record = deepcopy(graph), deepcopy(record)
    original["profile_id"] = "rasmussen-svedung-six-v1"
    original["question"] = (
        "How do organisation-wide backup policy and local shift procedure differ in the simulated notification pathway?"
    )
    changed_source(
        original_record,
        "context",
        "The synthetic shift procedure did not nominate who would check the backup queue.",
    )
    placement = {
        "node-policy": (
            "company_management",
            "Organisation-wide backup policy is distinguished from the local shift procedure.",
        ),
        "node-context": (
            "operational_management",
            "Local shift checking is an operational-management question, not a company-wide policy decision.",
        ),
        "node-queue": (
            "equipment",
            "The shared queue is the technical equipment under examination.",
        ),
        "node-availability": (
            "processes",
            "Conflicting reports concern activity and capacity in the simulated process.",
        ),
        "node-outcome": (
            "processes",
            "The outcome is a reported process event, not an assumed bottom-level category.",
        ),
    }
    for node in object_rows(original["nodes"]):
        node_id = node["node_id"]
        if not isinstance(node_id, str):
            raise ValueError("node_id must be text")
        node["level_id"], node["placement_rationale"] = placement[node_id]
    original_gaps = original["gaps"]
    if not is_array(original_gaps):
        raise ValueError("original gaps must be an array")
    original_gaps[1] = (
        "The local shift-procedure factor remains a candidate without an established outcome connection."
    )
    rebind(original, original_record)
    scenarios.append(
        {
            "scenario_id": "management-versus-operations",
            "purpose": "Distinguish organisation-wide policy, local shift procedure, equipment and process outcomes under the existing original profile.",
            "graph": original,
            "record": original_record,
        }
    )

    action_record = deepcopy(record)
    action = object_rows(action_record["actions"])[0]
    action.update(
        status="implemented",
        effectiveness_state="ineffective",
        implementation_evidence_ids=["evidence-queue"],
        residual_risk="A simulated fallback was installed but the queue delay persisted.",
    )
    action_graph = deepcopy(healthcare)
    rebind(action_graph, action_record)
    scenarios.append(
        {
            "scenario_id": "implemented-but-ineffective",
            "purpose": "Keep completed implementation separate from effectiveness and residual risk.",
            "graph": action_graph,
            "record": action_record,
        }
    )

    connected_record, connected_graph = deepcopy(record), deepcopy(graph)
    text = (
        "Synthetic notification event at 2026-01-01T10:00:00Z.\n"
        "Synthetic access event at 2026-01-01T10:20:00Z.\n"
        "Synthetic late recording at 2026-01-01T10:30:00Z.\n"
        "One account states availability at 2026-01-01T10:21:00Z; another at 2026-01-01T10:25:00Z.\n"
        "The simulated notification preceded access.\n"
        "A synthetic demonstration reports pulse was 90 bpm."
    )
    source_id, case_id = "source-clock", record["case_id"]
    source = {
        "id": source_id,
        "version": 2,
        "case_id": case_id,
        "state": "present",
        "content": text,
        "fingerprint": "sha256:" + sha256(text.encode()).hexdigest(),
    }

    def span(quote: str) -> JsonObject:
        start = len(text[: text.index(quote)].encode())
        return {
            "case_id": case_id,
            "source_id": source_id,
            "source_version": 2,
            "source_sha256": source["fingerprint"],
            "coordinate_system": "utf8-byte",
            "start_byte": start,
            "end_byte": start + len(quote.encode()),
            "text": quote,
        }

    timeline_case = {
        "case_id": case_id,
        "permitted_view": "synthetic-d2-timeline-only",
        "sources": [source],
        "recipients": ["role-facilitator", "role-reviewer"],
        "events": [
            {"id": "notification", "evidence": span("Synthetic notification event")},
            {"id": "access", "evidence": span("Synthetic access event")},
        ],
        "clocks": [
            {
                "id": "event-notification",
                "event_id": "notification",
                "kind": "event",
                "recipient_id": None,
                "evidence": span("2026-01-01T10:00:00Z"),
            },
            {
                "id": "event-access",
                "event_id": "access",
                "kind": "event",
                "recipient_id": None,
                "evidence": span("2026-01-01T10:20:00Z"),
            },
            {
                "id": "recorded",
                "event_id": "notification",
                "kind": "recording",
                "recipient_id": None,
                "evidence": span("2026-01-01T10:30:00Z"),
            },
            {
                "id": "available-first",
                "event_id": "notification",
                "kind": "availability",
                "recipient_id": "role-facilitator",
                "evidence": span("2026-01-01T10:21:00Z"),
            },
            {
                "id": "available-other",
                "event_id": "notification",
                "kind": "availability",
                "recipient_id": "role-facilitator",
                "evidence": span("2026-01-01T10:25:00Z"),
            },
        ],
        "relations": [
            {
                "id": "reported-order",
                "before_event_id": "notification",
                "after_event_id": "access",
                "evidence": span("The simulated notification preceded access"),
            }
        ],
        "amendments": [],
    }
    extraction_case = {
        "case_id": case_id,
        "permitted_view": "synthetic-d1-extraction-only",
        "date_order": "unknown",
        "sources": [source],
    }
    extraction, timeline = extract_case(extraction_case), assemble_timeline(timeline_case)
    connected_sources = connected_record["sources"]
    connected_evidence = connected_record["evidence"]
    if not is_array(connected_sources) or not is_array(connected_evidence):
        raise ValueError("record sources and evidence must be arrays")
    connected_sources.append(
        {
            "source_id": source_id,
            "source_type": "record",
            "title": "Generated synthetic chronology context",
            "fingerprint": fingerprint(text),
            "acquired_at": "2026-11-16T00:00:00Z",
            "authority": "generated synthetic training fixture",
            "screening_state": "included",
        }
    )
    connected_evidence.append(
        {
            "evidence_id": "evidence-clock",
            "source_id": source_id,
            "content": "Synthetic notification event",
            "fingerprint": fingerprint("Synthetic notification event"),
            "custody_state": "verified",
            "redacted": False,
        }
    )
    connected_evidence.append(
        {
            "evidence_id": "evidence-quantity",
            "source_id": source_id,
            "content": "90 bpm",
            "fingerprint": fingerprint("90 bpm"),
            "custody_state": "verified",
            "redacted": False,
        }
    )
    rebind(connected_graph, connected_record)
    observation = next(row for row in extraction["observations"] if row["text"] == "90 bpm")
    links = [
        {
            "node_id": "node-outcome",
            "evidence_id": "evidence-clock",
            "output_kind": "chronology",
            "item_id": "notification",
            "rationale": "Separate synthetic chronology context; original outcome evidence is unchanged and this link does not confirm a delayed clinical alert.",
        },
        {
            "node_id": "node-context",
            "evidence_id": "evidence-quantity",
            "output_kind": "extraction",
            "item_id": observation["observation_id"],
            "rationale": "Illustrate exact source-span binding only; this quantity does not explain the notification pathway.",
        },
    ]
    scenarios.append(
        {
            "scenario_id": "late-and-conflicting-clocks",
            "purpose": "Preserve late recording, disputed availability, unknown reviewer availability and asserted versus interval ordering.",
            "graph": connected_graph,
            "record": connected_record,
        }
    )
    connector: JsonObject = {
        "graph": connected_graph,
        "record": connected_record,
        "links": links,
        "extraction_case": extraction_case,
        "extraction": extraction,
        "timeline_case": timeline_case,
        "timeline": timeline,
    }
    packet = connect_admitted_outputs(
        connected_graph,
        connected_record,
        links,
        extraction_case=extraction_case,
        extraction=extraction,
        timeline_case=timeline_case,
        timeline=timeline,
    )
    for scenario in scenarios:
        errors = validate_accimap(scenario["graph"], scenario["record"])
        if errors:
            raise ValueError(errors)
    return {
        "schema_version": "accimap-development-scenarios-1.0",
        "dataset": "generated-synthetic-only",
        "case_family_count": 1,
        "scenario_count": len(scenarios),
        "independent_human_observations": 0,
        "scenarios": scenarios,
        "connector": connector,
        "rendering": {
            "healthcare": {"graph": healthcare, "record": record},
            "original": {"graph": original, "record": original_record},
        },
    }, packet


def main() -> None:
    fixture, packet = build()
    for name, value in (("fixtures.json", fixture), ("connected-packet.json", packet)):
        (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    for name, value in require_object(fixture["rendering"], context="rendering").items():
        pair = require_object(value, context="rendering pair")
        (OUT / (name + ".mmd")).write_text(
            render_investigation_mermaid(pair["graph"], pair["record"])
        )


if __name__ == "__main__":
    main()
