"""Recreate the authored development fixture; expected relations are explicit."""

import argparse
import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from tools.evidence_core import fingerprint

T1 = "2026-12-01T08:00:00Z"
T2 = "2026-12-01T08:30:00Z"
T3 = "2026-12-01T09:00:00Z"


def source(cid, sid, text, version=1):
    return {
        "case_id": cid,
        "id": sid,
        "version": version,
        "state": "present",
        "content": text,
        "fingerprint": "sha256:" + sha256(text.encode()).hexdigest(),
    }


def span(cid, sid, text, quote, version=1):
    start = text.index(quote)
    return {
        "case_id": cid,
        "source_id": sid,
        "source_version": version,
        "source_sha256": "sha256:" + sha256(text.encode()).hexdigest(),
        "coordinate_system": "utf8-byte",
        "start_byte": len(text[:start].encode()),
        "end_byte": len(text[: start + len(quote)].encode()),
        "text": quote,
    }


def make(cid, times, relations=()):
    timeline = {
        "case_id": cid,
        "permitted_view": "synthetic-d2-timeline-only",
        "sources": [],
        "recipients": ["r1", "r2"],
        "events": [],
        "clocks": [],
        "relations": [],
        "amendments": [],
    }
    decision = {
        "permitted_view": "synthetic-d3-decision-only",
        "recipient_id": "r1",
        "cutoff_utc": "2026-12-01T10:00:00Z",
        "timeline": timeline,
        "entitlements": [],
        "labels": [],
    }
    for i, moment in enumerate(times, 1):
        eid, sid = f"e{i}", f"s{i}"
        quote = f"Observation {i} was documented."
        available = "2026-12-01T09:30:00Z"
        text = quote + "\n" + (f"Event: {moment}\n" if moment else "") + f"Available: {available}\n"
        timeline["sources"].append(source(cid, sid, text))
        timeline["events"].append({"id": eid, "evidence": span(cid, sid, text, quote)})
        if moment:
            timeline["clocks"].append(
                {
                    "id": f"t{i}",
                    "event_id": eid,
                    "kind": "event",
                    "recipient_id": None,
                    "evidence": span(cid, sid, text, moment),
                }
            )
        timeline["clocks"].append(
            {
                "id": f"a{i}",
                "event_id": eid,
                "kind": "availability",
                "recipient_id": "r1",
                "evidence": span(cid, sid, text, available),
            }
        )
        decision["entitlements"].append(
            {
                "source_id": sid,
                "source_version": 1,
                "recipient_id": "r1",
                "first_available_utc": available,
            }
        )
        decision["labels"].append({"event_id": eid, "kind": "observation", "speaker_role": None})
    if relations:
        text = "\n".join(f"{left} was documented before {right}." for left, right in relations)
        timeline["sources"].append(source(cid, "s9", text))
        decision["entitlements"].append(
            {
                "source_id": "s9",
                "source_version": 1,
                "recipient_id": "r1",
                "first_available_utc": "2026-12-01T09:30:00Z",
            }
        )
        for i, (left, right) in enumerate(relations, 1):
            quote = f"{left} was documented before {right}."
            timeline["relations"].append(
                {
                    "id": f"r{i}",
                    "before_event_id": left,
                    "after_event_id": right,
                    "evidence": span(cid, "s9", text, quote),
                }
            )
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = []

    def add(cid, decision, expected, right="e2"):
        cases.append(
            {
                "id": cid,
                "root_family_id": "f001",
                "decision_case": decision,
                "queries": [
                    {
                        "id": "q1",
                        "left_event_id": "e1",
                        "right_event_id": right,
                        "expected": expected,
                    }
                ],
            }
        )

    add("c001", make("c001", [T1, T2]), "before")
    add("c002", make("c002", [T3, T2]), "after")
    add("c003", make("c003", [T1, T1]), "same_reported_time")
    add("c004", make("c004", [None, None]), "unknown")
    add("c005", make("c005", [None, None], [("e1", "e2"), ("e2", "e1")]), "inconsistent")
    add(
        "c006", make("c006", [None, None, None], [("e1", "e2"), ("e2", "e3")]), "before", right="e3"
    )
    for cid, outcome in [
        ("c007", "The later outcome was favourable."),
        ("c008", "The later outcome was unfavourable."),
    ]:
        decision = make("c007", [T1, T2])
        text = outcome + "\nEvent: 2026-12-01T11:00:00Z\nAvailable: 2026-12-01T12:00:00Z"
        timeline = decision["timeline"]
        timeline["sources"].append(source("c007", "s3", text))
        timeline["events"].append({"id": "e3", "evidence": span("c007", "s3", text, outcome)})
        for clock, kind, moment in [
            ("t3", "event", "2026-12-01T11:00:00Z"),
            ("a3", "availability", "2026-12-01T12:00:00Z"),
        ]:
            timeline["clocks"].append(
                {
                    "id": clock,
                    "event_id": "e3",
                    "kind": kind,
                    "recipient_id": "r1" if kind == "availability" else None,
                    "evidence": span("c007", "s3", text, moment),
                }
            )
        decision["entitlements"].append(
            {
                "source_id": "s3",
                "source_version": 1,
                "recipient_id": "r1",
                "first_available_utc": "2026-12-01T12:00:00Z",
            }
        )
        decision["labels"].append({"event_id": "e3", "kind": "outcome", "speaker_role": None})
        add(cid, decision, "before")

    decision = make("c009", [T3, T2])
    text = "Correction replaces the original event clock.\nCorrected event: 2026-12-01T08:00:00Z"
    decision["timeline"]["sources"].append(source("c009", "s1", text, 2))
    decision["timeline"]["clocks"].append(
        {
            "id": "t1v2",
            "event_id": "e1",
            "kind": "event",
            "recipient_id": None,
            "evidence": span("c009", "s1", text, T1, 2),
        }
    )
    decision["timeline"]["amendments"].append(
        {
            "id": "m1",
            "earlier_clock_id": "t1",
            "later_clock_id": "t1v2",
            "evidence": span(
                "c009", "s1", text, "Correction replaces the original event clock.", 2
            ),
        }
    )
    decision["entitlements"].append(
        {
            "source_id": "s1",
            "source_version": 2,
            "recipient_id": "r1",
            "first_available_utc": "2026-12-01T13:00:00Z",
        }
    )
    add("c009", decision, "after")
    later = deepcopy(decision)
    later["cutoff_utc"] = "2026-12-01T14:00:00Z"
    add("c010", later, "before")
    for cid in ["c011", "c012", "c013", "c014"]:
        add(cid, make(cid, [T1, T2]), "before")
    manifest = {
        "schema_version": "cognitive-autopsy-comparison-1.0",
        "data_class": "caller-declared-synthetic-only",
        "reference_origin": "separately-authored-visible-development-fixture",
        "cases": cases,
    }
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    (args.output / "manifest.fingerprint").write_text(
        fingerprint(manifest) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "manifest_fingerprint": fingerprint(manifest),
                "cases": len(cases),
                "families": len({row["root_family_id"] for row in cases}),
            }
        )
    )


if __name__ == "__main__":
    main()
