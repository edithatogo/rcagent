"""Source-linked XmR process-behaviour monitoring view using the existing extension."""

from __future__ import annotations

import math

from tools.investigation_representations import (
    View,
    admit_record,
    entity_index,
    extension_quote,
    json_object,
    make_view,
    text,
)
from tools.investigation_worksheet import (
    canonical_ids,
    optional_statement,
    replay_verify,
    resolve_worksheet,
    serialize_extension_model,
    shape,
)
from tools.json_shapes import JsonObject, is_array

XMRCHART_PROFILE = "wheeler-xmr-monitoring-1"
TITLE = "Supplied XmR process-behaviour monitoring view"
DESCRIPTION = (
    "Generated synthetic source-linked XmR series using a frozen baseline (n=2 moving range, "
    "d2=1.128, D4=3.267). Stability is a supplied declaration; gaps are never bridged or imputed."
)


def _compute_xmr(values: list[float | None], baseline: int) -> JsonObject:
    baseline_vals: list[float] = []
    for idx in range(baseline):
        item = values[idx]
        if item is None:
            raise ValueError("xmrchart baseline contains missing observations")
        baseline_vals.append(item)
    moving_ranges: list[float | None] = []
    for idx, val in enumerate(values):
        if idx == 0 or val is None or values[idx - 1] is None:
            moving_ranges.append(None)
        else:
            prev = values[idx - 1]
            if prev is None:
                moving_ranges.append(None)
            else:
                moving_ranges.append(abs(val - prev))
    baseline_ranges = [r for r in moving_ranges[1:baseline] if r is not None]
    mean = sum(baseline_vals) / baseline
    mean_mr = sum(baseline_ranges) / (baseline - 1)
    spread = 3.0 * mean_mr / 1.128
    lower = mean - spread
    upper = mean + spread
    mr_upper = 3.267 * mean_mr
    if not all(math.isfinite(x) for x in (mean, mean_mr, lower, upper, mr_upper)):
        raise ValueError("xmrchart baseline calculation overflow")
    degenerate = mean_mr == 0.0
    ind_signals = (
        []
        if degenerate
        else [i for i, v in enumerate(values) if v is not None and (v < lower or v > upper)]
    )
    mr_signals = (
        []
        if degenerate
        else [i for i, r in enumerate(moving_ranges) if r is not None and r > mr_upper]
    )
    return {
        "mean": mean,
        "meanMovingRange": mean_mr,
        "lowerLimit": lower,
        "upperLimit": upper,
        "movingRangeUpperLimit": mr_upper,
        "movingRanges": moving_ranges,
        "individualSignals": ind_signals,
        "movingRangeSignals": mr_signals,
        "baseline": baseline,
        "degenerate": degenerate,
    }


def project_xmrchart(
    record: object,
    spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    source = admit_record(record, expected_fingerprint, data_class)
    supplied = json_object(spec, "XmR worksheet")
    shape(
        supplied,
        {
            "schema_version",
            "scope_statement_id",
            "assumption_statement_ids",
            "series_name",
            "units",
            "values",
            "baseline",
            "baseline_stable",
            "denominator",
            "review_ids",
            "decision_statement_ids",
            "action_ids",
        },
        set(),
        "XmR worksheet",
    )
    if supplied["schema_version"] != "xmrchart-1":
        raise ValueError("xmrchart schema_version must be xmrchart-1")
    indexed = entity_index(source)

    scope_id = optional_statement(
        supplied["scope_statement_id"], indexed, context="XmR scope statement id"
    )
    assumptions = canonical_ids(supplied["assumption_statement_ids"], "statements", indexed)
    review_ids = canonical_ids(supplied["review_ids"], "reviews", indexed)
    decision_ids = canonical_ids(supplied["decision_statement_ids"], "statements", indexed)
    action_ids = canonical_ids(supplied["action_ids"], "actions", indexed)

    series_name = text(supplied["series_name"], "XmR series_name")
    extension_quote(series_name)
    units = text(supplied["units"], "XmR units")
    extension_quote(units)
    baseline_stable = supplied["baseline_stable"]
    if not isinstance(baseline_stable, bool):
        raise ValueError("XmR baseline_stable must be a boolean")
    denominator = text(supplied["denominator"], "XmR denominator")
    if denominator not in {"none", "fixed"}:
        raise ValueError("XmR denominator must be none or fixed")
    raw_values = supplied["values"]
    if not is_array(raw_values) or len(raw_values) < 2 or len(raw_values) > 4096:
        raise ValueError("XmR values must contain 2..4096 observations")
    values: list[float | None] = []
    for item in raw_values:
        if item is None:
            values.append(None)
        elif (
            isinstance(item, bool)
            or not isinstance(item, (int, float))
            or not math.isfinite(float(item))
        ):
            raise ValueError("XmR observations must be finite numbers or null gaps")
        else:
            values.append(float(item))
    baseline = supplied["baseline"]
    if (
        isinstance(baseline, bool)
        or not isinstance(baseline, int)
        or baseline < 2
        or baseline > len(values)
    ):
        raise ValueError("XmR baseline must be an integer in 2..len(values)")

    xmr_summary = _compute_xmr(values, baseline)
    # Preserve exact JSON numeric spelling from supplied input for TS render_model equality.
    render_values: list[object] = list(raw_values)
    render_model: JsonObject = {
        "kind": "xmrchart",
        "title": TITLE,
        "description": DESCRIPTION,
        "accessibilityTitle": TITLE,
        "nodes": [],
        "edges": [],
        "loops": [],
        "options": {
            "measure": "individual",
            "units": units,
            "baselineStable": baseline_stable,
            "denominator": denominator,
            "rule": "three_sigma",
        },
        "series": {"name": series_name, "values": render_values},
        "baseline": baseline,
    }
    worksheet, missing = resolve_worksheet(
        scope_statement_id=scope_id,
        assumption_statement_ids=assumptions,
        review_ids=review_ids,
        decision_statement_ids=decision_ids,
        action_ids=action_ids,
        indexed=indexed,
    )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied,
        "render_model": render_model,
        "xmr_summary": xmr_summary,
        "worksheet": worksheet,
        "missing_selections": missing,
        "source_linked_partial_inventory": True,
        "specialist_structural_validation_performed": False,
        "specialist_structural_validation_required": "validateXmrchart in the public TypeScript consumer",
        "operational_stability_established": False,
        "causation_established": False,
        "method_approval_inferred": False,
    }
    return make_view(
        method="xmrchart",
        profile=XMRCHART_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied},
        mermaid=serialize_extension_model(render_model),
        reading=reading,
        limitations=[
            "XmR limits are exploratory NIST n=2 calculations over a declared baseline; stability is a supplied assertion, not a result.",
            "Missing observations (null) break adjacent moving ranges and are never bridged or imputed.",
            "Python admission replays canonical references; validateXmrchart in the public TypeScript consumer owns independent limit verification.",
        ],
    )


def verify_xmrchart_view(view: object) -> bool:
    return replay_verify(
        view,
        method="xmrchart",
        profile=XMRCHART_PROFILE,
        projector=project_xmrchart,
    )
