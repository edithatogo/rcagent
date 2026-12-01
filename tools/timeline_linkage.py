"""Link controlled, invented clauses to the existing D0/D2 contracts.

One clause per line: ``[Actor] performed "action" at ISO; recorded at ISO;
available to [Recipient] at ISO.`` Event clocks and suffixes are optional.
``did not perform``, ``planned`` and ``may have performed`` retain assertion
status. ISO alternatives use `` or ``; unresolved clocks never acquire an
anchor. This visible development baseline is not a clinical narrative parser.

The adapter declares D2 input annotations; D2 still does not interpret actors
or polarity. Every line remains visible, including abstentions. Assertions,
source versions and repetitions are never merged. Availability is not reading.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw07_d0_demo import SpanObservation, inspect_case
from tools.faw09_d2_clock import interpret_clock
from tools.faw09_d2_timeline import VIEW as D2_VIEW
from tools.faw09_d2_timeline import ClockKind, assemble_timeline
from tools.json_shapes import JsonObject, is_array, require_object

VIEW = "synthetic-timeline-linkage-only"
RULE_VERSION = "synthetic-clause-linkage-1.0"
_ACTOR = r'\[[^\[\]";\r\n]{1,64}\]'
_STAMP = (
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    r"(?:T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?)?(?:Z|[+-][0-9]{2}:[0-9]{2})?"
)
_CLOCK = rf"(?:unknown|{_STAMP}(?: or {_STAMP}){{0,3}})"
_HEAD = re.compile(
    rf"(?P<actor>{_ACTOR}) "
    r"(?P<verb>performed|did not perform|planned|may have performed) "
    rf'"(?P<action>[^";\r\n]{{1,160}})"(?: at (?P<clock>{_CLOCK}))?'
)
_RECORDING = re.compile(rf"recorded at (?P<clock>{_CLOCK})")
_AVAILABILITY = re.compile(rf"available to (?P<recipient>{_ACTOR}) at (?P<clock>{_CLOCK})")
_ASSERTIONS = {
    "performed": "affirmed",
    "did not perform": "negated",
    "planned": "planned",
    "may have performed": "uncertain",
}


@dataclass(frozen=True)
class _Clock:
    kind: ClockKind
    recipient: str | None
    bounds: tuple[int, int]
    clause: tuple[int, int]
    recipient_bounds: tuple[int, int] | None = None


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("linkage requires text")
    return value


def _parse(raw: str) -> tuple[re.Match[str], list[_Clock]] | None:
    line = raw.rstrip("\r\n")
    if not line.endswith("."):
        return None
    parts = line[:-1].split("; ")
    if len(parts) > 33:
        raise ValueError("linkage clause exceeds 32 clock suffixes")
    head = _HEAD.fullmatch(parts[0])
    if head is None:
        return None
    clocks: list[_Clock] = []
    if head.group("clock") is not None:
        low, high = head.span("clock")
        clocks.append(_Clock("event", None, (low, high), (low - 3, high)))
    start = len(parts[0]) + 2
    for part in parts[1:]:
        match = _RECORDING.fullmatch(part)
        kind: ClockKind = "recording"
        recipient = None
        recipient_bounds = None
        if match is None:
            match = _AVAILABILITY.fullmatch(part)
            if match is None:
                return None
            kind, recipient = "availability", match.group("recipient")
            a, b = match.span("recipient")
            recipient_bounds = (start + a, start + b)
        a, b = match.span("clock")
        clocks.append(
            _Clock(
                kind,
                recipient,
                (start + a, start + b),
                (start, start + len(part)),
                recipient_bounds,
            )
        )
        start += len(part) + 2
    return head, clocks


def _bind(
    source: JsonObject,
    start: int,
    prefix: str,
    ranges: dict[str, tuple[int, int]],
) -> dict[str, SpanObservation]:
    text = _text(source["content"])
    evidence: list[JsonObject] = [
        {
            "id": f"{prefix}:{label}",
            "case_id": source["case_id"],
            "source_id": source["id"],
            "source_version": source["version"],
            "source_sha256": source["fingerprint"],
            "coordinate_system": "utf8-byte",
            "start_byte": len(text[: start + low].encode("utf-8")),
            "end_byte": len(text[: start + high].encode("utf-8")),
            "text": text[start + low : start + high],
        }
        for label, (low, high) in ranges.items()
    ]
    verified: dict[str, SpanObservation] = {}
    for offset in range(0, len(evidence), 64):
        admitted = inspect_case(
            {
                "case_id": source["case_id"],
                "sources": [source],
                "evidence": evidence[offset : offset + 64],
            }
        )
        if admitted["status"] != "accepted":
            raise ValueError("linkage evidence admission failed: " + "; ".join(admitted["errors"]))
        verified.update((span["evidence_id"], span) for span in admitted["spans"])
    return {label: verified[f"{prefix}:{label}"] for label in ranges}


def _d2_span(span: SpanObservation) -> JsonObject:
    return {key: value for key, value in span.items() if key not in ("evidence_id", "verified")}


def _analyse(
    source: JsonObject, start: int, raw: str, identity: str
) -> tuple[JsonObject, JsonObject | None, list[JsonObject]]:
    parsed = _parse(raw)
    ranges = {"segment": (0, len(raw))}
    if parsed is None:
        span = _bind(source, start, identity, ranges)["segment"]
        return (
            {
                "status": "abstained",
                "event_id": None,
                "evidence": span,
                "reasons": ["unsupported_clause"],
            },
            None,
            [],
        )
    head, clocks = parsed
    ranges.update(
        event=(0, len(raw.rstrip("\r\n"))),
        actor=head.span("actor"),
        action=head.span("action"),
        assertion=head.span("verb"),
    )
    for index, clock in enumerate(clocks):
        ranges[f"time-{index}"] = clock.bounds
        ranges[f"role-{index}"] = clock.clause
        if clock.recipient_bounds is not None:
            ranges[f"recipient-{index}"] = clock.recipient_bounds
    spans = _bind(source, start, identity, ranges)
    reasons = [] if any(clock.kind == "event" for clock in clocks) else ["missing_event_clock"]
    links: list[JsonObject] = []
    d2_clocks: list[JsonObject] = []
    for index, clock in enumerate(clocks):
        clock_id = f"{identity}:clock-{index}"
        time = spans[f"time-{index}"]
        normalisation = interpret_clock(time["text"])
        if normalisation["status"] != "resolved":
            reasons.append("clock_" + normalisation["status"])
        links.append(
            {
                "clock_id": clock_id,
                "kind": clock.kind,
                "recipient_id": clock.recipient,
                "time_evidence": time,
                "clause_evidence": spans[f"role-{index}"],
                "recipient_evidence": spans.get(f"recipient-{index}"),
                "normalisation": normalisation,
            }
        )
        d2_clocks.append(
            {
                "id": clock_id,
                "event_id": identity,
                "kind": clock.kind,
                "recipient_id": clock.recipient,
                "evidence": _d2_span(time),
            }
        )
    annotation: JsonObject = {
        "event_id": identity,
        "actor": head.group("actor"),
        "assertion": _ASSERTIONS[head.group("verb")],
        "action": head.group("action"),
        "evidence": spans["event"],
        "actor_evidence": spans["actor"],
        "action_evidence": spans["action"],
        "assertion_evidence": spans["assertion"],
        "clock_links": links,
    }
    return (
        {
            "status": "partial" if reasons else "recognised",
            "event_id": identity,
            "evidence": spans["segment"],
            "reasons": list(dict.fromkeys(reasons)),
        },
        annotation,
        d2_clocks,
    )


def link_narrative(case: object) -> JsonObject:
    """Admit exact sources, recognise at most 16 lines, and declare D2 bindings.

    Input keys are exactly ``case_id``, ``permitted_view`` and D0 ``sources``.
    D2 resource limits also apply (32 clocks, 16 recipients). Rejection raises
    ValueError; unsupported grammar yields source-bound abstention, never a
    finding of no events. No input trimming, clock fallback or entity merging.
    """
    record = require_object(case, context="linkage input")
    if set(record) != {"case_id", "permitted_view", "sources"}:
        raise ValueError("linkage input fields must be case_id, permitted_view and sources")
    if record["permitted_view"] != VIEW:
        raise ValueError("linkage requires the synthetic-timeline-linkage-only permitted view")
    values = record["sources"]
    if not is_array(values):
        raise ValueError("linkage sources must be an array")
    if not 1 <= len(values) <= 32:
        raise ValueError("linkage requires 1 to 32 sources")
    sources = [require_object(value, context="source") for value in values]
    d2: JsonObject = {
        "case_id": record["case_id"],
        "permitted_view": D2_VIEW,
        "sources": sources,
        "recipients": [],
        "events": [],
        "clocks": [],
        "relations": [],
        "amendments": [],
    }
    # Validate all source shapes, versions, cases and hashes before parsing.
    assemble_timeline(d2)
    sources.sort(key=lambda source: (_text(source["id"]), canonical_bytes(source["version"])))
    segments: list[JsonObject] = []
    annotations: list[JsonObject] = []
    events: list[JsonObject] = []
    clocks: list[JsonObject] = []
    recipients: set[str] = set()
    for source in sources:
        start = 0
        for raw in _text(source["content"]).splitlines(keepends=True):
            if len(segments) >= 16:
                raise ValueError("linkage exceeds 16 source lines")
            identity = f"event-{len(segments) + 1:04d}"
            segment, annotation, linked = _analyse(source, start, raw, identity)
            segments.append(segment)
            start += len(raw)
            if annotation is not None:
                annotations.append(annotation)
                event_span = require_object(annotation["evidence"], context="event evidence")
                events.append(
                    {
                        "id": identity,
                        "evidence": {
                            key: value
                            for key, value in event_span.items()
                            if key not in ("evidence_id", "verified")
                        },
                    }
                )
                clocks.extend(linked)
                recipients.update(
                    _text(clock["recipient_id"])
                    for clock in linked
                    if clock["recipient_id"] is not None
                )
    d2.update(events=events, clocks=clocks, recipients=sorted(recipients))
    timeline = assemble_timeline(d2)
    status = (
        "abstained"
        if not annotations
        else ("recognised" if all(row["status"] == "recognised" for row in segments) else "partial")
    )
    return {
        "schema_version": "timeline-linkage-1.0",
        "case_id": record["case_id"],
        "permitted_view": VIEW,
        "rule_version": RULE_VERSION,
        "status": status,
        "source_line_count": len(segments),
        "recognised_claim_count": len(annotations),
        "segments": segments,
        "annotations": annotations,
        "d2_input": d2,
        "timeline": timeline,
        "d2_input_provenance": {
            "origin": "caller-declared-adapter-output",
            "adapter_rule_version": RULE_VERSION,
            "input_fingerprint": fingerprint(d2),
            "semantic_validation": "not-established",
        },
        "limitations": [
            "Invented controlled clauses only; visible development tests are not qualification.",
            "A recognised assertion is not verified occurrence, reading or understanding.",
            "Unsupported text is abstention, not evidence that no event occurred.",
            "No coreference, source reconciliation, causal inference or duration extraction.",
            "D2 clock windows describe uncertainty about instants, not activity duration.",
        ],
    }


def verify_linkage(case: object, result: object) -> bool:
    """Check complete source-bound replay; this is not a semantic oracle."""
    expected = canonical_bytes(link_narrative(case))
    try:
        return canonical_bytes(result) == expected
    except (TypeError, ValueError, RecursionError, UnicodeError):
        return False
