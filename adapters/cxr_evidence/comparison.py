"""Conservative temporal/account cross-references, never clinical conclusions."""

from __future__ import annotations

from tools.json_shapes import JsonObject

from .contract import instant, number, rows, text_field, time_field


def _elapsed(first: JsonObject, second: JsonObject) -> float | None:
    if first["time_basis"] != second["time_basis"]:
        return None
    start, end = instant(first), instant(second)
    return None if start is None or end is None else (end - start).total_seconds()


def _availability(account: JsonObject, action: JsonObject) -> str:
    if account["recipient_ref"] != action["recipient_ref"]:
        return "different_recipient"
    cutoff = time_field(action, "occurred_at")
    deltas = [
        _elapsed(time_field(account, key), cutoff) for key in ("documented_at", "available_at")
    ]
    if any(delta is not None and delta < 0 for delta in deltas):
        return "after_action"
    if any(delta is None for delta in deltas):
        return "unknown"
    return "available_by_action"


def _question(
    kind: str,
    action: JsonObject,
    sources: list[str],
    *,
    signal_id: str | None = None,
    account_id: str | None = None,
    knowledge: str = "not_applicable",
    elapsed: float | None = None,
) -> JsonObject:
    return {
        "kind": kind,
        "signal_id": signal_id,
        "account_id": account_id,
        "action_id": action["action_id"],
        "source_refs": sorted(set(sources)),
        "knowledge_status": knowledge,
        "elapsed_seconds": elapsed,
    }


def _timing_questions(context: JsonObject, action: JsonObject) -> list[JsonObject]:
    questions: list[JsonObject] = []
    cutoff = time_field(action, "occurred_at")
    for key, kind in (
        ("acquisition", "action_relative_to_acquisition"),
        ("report_signed", "action_relative_to_report"),
    ):
        anchor = time_field(context, key)
        elapsed = _elapsed(anchor, cutoff)
        sources = [text_field(anchor, "source_ref"), text_field(cutoff, "source_ref")]
        if anchor["time_basis"] != cutoff["time_basis"]:
            questions.append(_question("time_basis_mismatch", action, sources, knowledge="unknown"))
        else:
            questions.append(_question(kind, action, sources, elapsed=elapsed))
        if key == "acquisition" and elapsed is not None and elapsed < 0:
            questions.append(_question("chronology_conflict", action, sources, elapsed=elapsed))
    available = time_field(context, "report_available")
    sources = [text_field(available, "source_ref"), text_field(cutoff, "source_ref")]
    if context["report_recipient_ref"] != action["recipient_ref"]:
        questions.append(
            _question("report_recipient_mismatch", action, sources, knowledge="different_recipient")
        )
    elif available["time_basis"] != cutoff["time_basis"]:
        questions.append(_question("time_basis_mismatch", action, sources, knowledge="unknown"))
    else:
        elapsed = _elapsed(available, cutoff)
        if elapsed is None:
            questions.append(
                _question("report_availability_unknown", action, sources, knowledge="unknown")
            )
        else:
            questions.append(
                _question(
                    "report_available_by_action"
                    if elapsed >= 0
                    else "action_precedes_report_availability",
                    action,
                    sources,
                    knowledge="available_by_action" if elapsed >= 0 else "after_action",
                    elapsed=elapsed,
                )
            )
    for first, second in (
        (time_field(context, "acquisition"), time_field(context, "report_signed")),
        (time_field(action, "occurred_at"), time_field(action, "documented_at")),
    ):
        elapsed = _elapsed(first, second)
        if elapsed is not None and elapsed < 0:
            questions.append(
                _question(
                    "chronology_conflict",
                    action,
                    [text_field(first, "source_ref"), text_field(second, "source_ref")],
                    elapsed=elapsed,
                )
            )
    return questions


def comparisons(context: JsonObject, result: JsonObject | None) -> list[JsonObject]:
    """Only supplied structured statements and known recipient clocks are compared.

    A score cutoff is a declared software review filter, not a clinical decision
    threshold. Model signals are always retrospective. An account's presence or
    availability is not proof that somebody perceived or read its contents.
    """
    signals: list[tuple[str, str]] = []
    if result is not None:
        for group, score_key, label_key in (
            ("tube_signals", "localisation_confidence", "device"),
            ("abnormality_signals", "score", "label"),
        ):
            for signal in rows(result[group]):
                if signal["status"] == "observed" and number(signal[score_key]) >= number(
                    context["review_threshold"]
                ):
                    signals.append((text_field(signal, "signal_id"), text_field(signal, label_key)))
    questions: list[JsonObject] = []
    accounts = rows(context["accounts"])
    by_id = {text_field(account, "account_id"): account for account in accounts}
    for action in rows(context["actions"]):
        questions.extend(_timing_questions(context, action))
        for account_id, account in by_id.items():
            documented, available = (
                time_field(account, "documented_at"),
                time_field(account, "available_at"),
            )
            elapsed = _elapsed(documented, available)
            if elapsed is not None and elapsed < 0:
                questions.append(
                    _question(
                        "chronology_conflict",
                        action,
                        [text_field(documented, "source_ref"), text_field(available, "source_ref")],
                        account_id=account_id,
                        elapsed=elapsed,
                    )
                )
        availability = {
            identifier: _availability(account, action) for identifier, account in by_id.items()
        }
        superseded: set[str] = set()
        for identifier, account in by_id.items():
            if availability[identifier] == "available_by_action":
                previous = account.get("supersedes")
                while isinstance(previous, str):
                    superseded.add(previous)
                    previous = by_id[previous].get("supersedes")
        for signal_id, topic in signals:
            contemporaneous = False
            for account_id, account in by_id.items():
                if account_id in superseded:
                    continue
                known = availability[account_id]
                sources = [
                    text_field(account, "source_ref"),
                    text_field(time_field(account, "available_at"), "source_ref"),
                    text_field(action, "source_ref"),
                ]
                if known != "available_by_action":
                    kind = "account_not_available_at_action"
                else:
                    contemporaneous = True
                    assertions = {
                        text_field(item, "topic"): text_field(item, "polarity")
                        for item in rows(account["assertions"])
                    }
                    kind = {
                        "affirmed": "signal_account_agreement",
                        "negated": "signal_account_disagreement",
                        "uncertain": "account_uncertain",
                        "not_mentioned": "signal_not_documented",
                    }[assertions.get(topic, "not_mentioned")]
                questions.append(
                    _question(
                        kind,
                        action,
                        sources,
                        signal_id=signal_id,
                        account_id=account_id,
                        knowledge=known,
                    )
                )
            if not contemporaneous:
                questions.append(
                    _question(
                        "no_contemporaneous_account",
                        action,
                        [text_field(action, "source_ref")],
                        signal_id=signal_id,
                        knowledge="unknown",
                    )
                )
    return sorted(
        questions,
        key=lambda item: (
            text_field(item, "action_id"),
            str(item["signal_id"] or ""),
            str(item["account_id"] or ""),
            text_field(item, "kind"),
            str(item["source_refs"]),
        ),
    )
