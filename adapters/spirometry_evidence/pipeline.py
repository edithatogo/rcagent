"""Compose extraction, evidence-aware checks and non-diagnostic reference patterns."""

from __future__ import annotations

import platform
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

from .extraction import (
    ExtractedCurve,
    ExtractionResult,
    Metric,
    OCRPort,
    Phase,
    PrintedValue,
    ReportLayout,
    extract_report,
)
from .quality import (
    CurveDiagnostics,
    Estimate,
    ManeuverInput,
    OperatorObservations,
    SessionQuality,
    analyse_volume_time,
    grade_session,
)
from .reference import ReferenceValues, assess_bronchodilator, assess_pattern
from .schemas import (
    CurveEvidence,
    ExecutionIdentity,
    MeasurementDiscrepancy,
    QualityEvidence,
    SessionDeclaration,
    SpirometryEvidenceReceipt,
)
from .serialization import digest


def _printed_estimate(value: PrintedValue) -> Estimate:
    """Keep the displayed rounding resolution in the comparison interval."""
    # Extraction preserves the whole printed row, including its metric label.
    token, unit = value.raw_token.split()[-2:]
    decimal_places = len(token.split(".")[1]) if "." in token else 0
    factor = {"ml": 0.001, "ml/s": 0.001, "l/min": 1 / 60, "%": 0.01}.get(unit.lower(), 1.0)
    return Estimate(value.value, 0.5 * 10.0**-decimal_places * factor, "reported")


def _diagnose_curve(
    curves: tuple[ExtractedCurve, ...], context: QualityEvidence | None
) -> CurveEvidence:
    first = curves[0]
    time_curve = next((curve for curve in curves if curve.kind == "volume_time"), None)
    flow_curve = next(
        (curve for curve in curves if curve.kind == "flow_volume" and curve.branch == "expiration"),
        None,
    )
    pef = span = None
    if (
        flow_curve is not None
        and "trace_extends_beyond_calibrated_tick_support" not in flow_curve.warnings
    ):
        pef = Estimate(
            max(point.y for point in flow_curve.points),
            flow_curve.y_calibration.uncertainty_units,
            "scan_estimate",
        )
        volume_values = [point.x for point in flow_curve.points]
        span = Estimate(
            max(volume_values) - min(volume_values),
            2 * flow_curve.x_calibration.uncertainty_units,
            "scan_estimate",
        )
    unavailable = "volume_time_curve_unavailable"
    diagnostics: CurveDiagnostics | None = None
    if time_curve is not None:
        if "trace_extends_beyond_calibrated_tick_support" in time_curve.warnings:
            unavailable = "volume_time_calibration_support_unverified"
        else:
            try:
                diagnostics = analyse_volume_time(
                    tuple((point.x, point.y) for point in time_curve.points),
                    baseline_complete=context.baseline_complete if context else False,
                    time_zero_s=context.time_zero_s if context else None,
                    volume_uncertainty_l=time_curve.y_calibration.uncertainty_units,
                    time_uncertainty_s=time_curve.x_calibration.uncertainty_units,
                )
                unavailable = ""
            except ValueError:
                # Preserve the original points; never repair them into a quality pass.
                unavailable = "volume_time_samples_outside_diagnostic_contract"
    geometry_flags = tuple(
        sorted(
            {
                warning
                for curve in curves
                for warning in curve.warnings
                if warning.endswith("_candidate")
            }
        )
    )
    return CurveEvidence(
        first.manoeuvre_id, first.phase, diagnostics, unavailable or None, pef, span, geometry_flags
    )


def _ratio(fev1: Estimate | None, fvc: Estimate | None) -> Estimate | None:
    if fev1 is None or fvc is None or fvc.low <= 0:
        return None
    value = fev1.value / fvc.value
    return Estimate(
        value,
        max(value - fev1.low / fvc.high, fev1.high / fvc.low - value),
        "scan_estimate",
    )


def compare_measurements(
    curve: CurveEvidence, printed: tuple[PrintedValue, ...]
) -> tuple[MeasurementDiscrepancy, ...]:
    """Compare explicitly associated printed/curve intervals without replacing either."""
    diagnostics = curve.diagnostics
    candidates: dict[Metric, Estimate | None] = {
        "FEV1": diagnostics.fev1_l if diagnostics else None,
        "FVC": diagnostics.fvc_l if diagnostics else None,
        "PEF": curve.flow_volume_pef_l_s,
        "FEV1/FVC": _ratio(diagnostics.fev1_l, diagnostics.fvc_l) if diagnostics else None,
    }
    results: list[MeasurementDiscrepancy] = []
    for value in printed:
        candidate = candidates[value.metric]
        if candidate is None:
            continue
        reported = _printed_estimate(value)
        if reported.high < candidate.low or reported.low > candidate.high:
            results.append(
                MeasurementDiscrepancy(
                    curve.manoeuvre_id, curve.phase, value.metric, reported, candidate
                )
            )
    return tuple(results)


def assemble_manoeuvre_input(
    evidence: CurveEvidence,
    printed: tuple[PrintedValue, ...],
    context: QualityEvidence | None,
    conflicts: tuple[MeasurementDiscrepancy, ...],
) -> ManeuverInput:
    """Compose a technical input while preserving conflicts and candidate artefacts."""
    reported = {value.metric: _printed_estimate(value) for value in printed}
    diagnostic = evidence.diagnostics
    observations = context.observations if context else OperatorObservations()
    flags = (*evidence.geometry_flags, *(diagnostic.flags if diagnostic is not None else ()))
    if flags:
        # A geometric suspicion is not a confirmed cough/closure. It does prevent
        # accepting a conflicting assertion that the relevant observation is clear.
        if any(
            flag.startswith("cough_like") or flag == "post_peak_expiratory_flow_reversal_candidate"
            for flag in flags
        ):
            observations = replace(
                observations,
                cough_first_second=True if observations.cough_first_second is True else None,
            )
        if any(
            flag in flags
            for flag in (
                "possible_early_termination",
                "abrupt_cutoff_before_plateau",
                "terminal_expiratory_flow_above_zero_candidate",
            )
        ):
            observations = replace(
                observations,
                premature_termination_first_second=(
                    True if observations.premature_termination_first_second is True else None
                ),
                premature_termination_later=True
                if observations.premature_termination_later is True
                else None,
            )
    fev1 = reported.get("FEV1") or (diagnostic.fev1_l if diagnostic else None)
    fvc = reported.get("FVC") or (diagnostic.fvc_l if diagnostic else None)
    if conflicts:
        fev1 = fvc = None
    return ManeuverInput(
        evidence.manoeuvre_id,
        evidence.phase,
        fev1_l=fev1,
        fvc_l=fvc,
        bev_l=(context.bev_l if context else None) or (diagnostic.bev_l if diagnostic else None),
        expiration_s=(context.expiration_s if context else None)
        or (diagnostic.expiration_s if diagnostic else None),
        last_second_change_l=(context.last_second_change_l if context else None)
        or (diagnostic.last_second_change_l if diagnostic else None),
        fivc_l=context.fivc_l if context else None,
        observations=observations,
    )


def _contexts(
    extraction: ExtractionResult,
    supplemental: tuple[QualityEvidence, ...],
    declarations: tuple[SessionDeclaration, ...],
) -> tuple[dict[tuple[Phase, str], QualityEvidence], dict[Phase, SessionDeclaration]]:
    if type(supplemental) is not tuple or type(declarations) is not tuple:
        raise ValueError("supplemental quality and session declarations must be immutable tuples")
    keys = {(curve.phase, curve.manoeuvre_id) for curve in extraction.curves}
    supplied: dict[tuple[Phase, str], QualityEvidence] = {}
    for context in supplemental:
        if type(context) is not QualityEvidence:
            raise ValueError("supplemental quality requires typed evidence")
        key = (context.phase, context.manoeuvre_id)
        if key not in keys or key in supplied:
            raise ValueError("supplemental quality identity is absent or duplicated")
        supplied[key] = context
    inventory: dict[Phase, SessionDeclaration] = {}
    for declaration in declarations:
        if type(declaration) is not SessionDeclaration:
            raise ValueError("session declaration requires typed evidence")
        expected = {identifier for phase, identifier in keys if phase == declaration.phase}
        if set(declaration.manoeuvre_order) != expected or declaration.phase in inventory:
            raise ValueError("declared session inventory differs from the extracted manoeuvres")
        inventory[declaration.phase] = declaration
    return supplied, inventory


def build_receipt(
    path: Path,
    layout: ReportLayout,
    *,
    age_years: float,
    data_class: str,
    ocr: OCRPort | None = None,
    supplemental_quality: tuple[QualityEvidence, ...] = (),
    session_declarations: tuple[SessionDeclaration, ...] = (),
    reference: ReferenceValues | None = None,
    bronchodilator_comparable: bool = False,
) -> SpirometryEvidenceReceipt:
    """Analyse invented reports; all effort/inventory declarations remain explicit.

    No model is invoked. Source-level classification by the caller is required
    and does not constitute de-identification of real documents.
    """
    if data_class != "generated_synthetic":
        raise ValueError("this adapter accepts generated-synthetic sources only")
    if type(bronchodilator_comparable) is not bool:
        raise ValueError("bronchodilator comparability must be bool")
    extraction = extract_report(path, layout, data_class="generated_synthetic", ocr=ocr)
    contexts, inventory = _contexts(extraction, supplemental_quality, session_declarations)
    key_map: dict[tuple[Phase, str], None] = {}
    for curve in extraction.curves:
        key_map[(curve.phase, curve.manoeuvre_id)] = None
    keys = tuple(key_map)
    curves: list[CurveEvidence] = []
    measurements: dict[tuple[Phase, str], ManeuverInput] = {}
    discrepancies: list[MeasurementDiscrepancy] = []
    limitations = [
        "synthetic_template_engineering_only_no_clinical_qualification",
        "source_declaration_is_not_a_patient_data_detector",
        "scan_geometry_cannot_establish_absent_cough_leak_or_device_zero_error",
        "printed_values_and_curves_share_one_source_not_independent_corroboration",
        "reference_comparisons_are_not_diagnoses_restriction_requires_lung_volumes",
        "model_port_is_not_a_model_runner_or_network_sandbox",
    ]
    if any(value.association == "session_summary" for value in extraction.printed_values):
        limitations.append("summary_values_retained_without_assigning_them_to_selected_loops")
    for key in keys:
        source_curves = tuple(
            curve for curve in extraction.curves if (curve.phase, curve.manoeuvre_id) == key
        )
        context = contexts.get(key)
        evidence = _diagnose_curve(source_curves, context)
        printed = tuple(
            value
            for value in extraction.printed_values
            if (value.phase, value.manoeuvre_id) == key and value.association == "manoeuvre"
        )
        conflicts = compare_measurements(evidence, printed)
        discrepancies.extend(conflicts)
        measurements[key] = assemble_manoeuvre_input(evidence, printed, context, conflicts)
        curves.append(evidence)
    sessions: list[SessionQuality] = []
    for phase in ("pre", "post"):
        phase_key: Phase = "pre" if phase == "pre" else "post"
        phase_keys = [key for key in keys if key[0] == phase_key]
        if not phase_keys:
            continue
        declaration = inventory.get(phase_key)
        ordered = (
            tuple(
                measurements[(phase_key, identifier)] for identifier in declaration.manoeuvre_order
            )
            if declaration
            else tuple(measurements[key] for key in phase_keys)
        )
        sessions.append(
            grade_session(
                ordered,
                phase=phase_key,
                age_years=age_years,
                complete_inventory=declaration.complete_inventory if declaration else False,
                acquisition_order_confirmed=declaration is not None,
            )
        )
    phases = {session.phase: session for session in sessions}
    response = (
        assess_bronchodilator(
            phases["pre"], phases["post"], reference, comparable=bronchodilator_comparable
        )
        if "pre" in phases and "post" in phases
        else None
    )
    if discrepancies:
        limitations.append("curve_table_discrepancy_withholds_affected_technical_assessment")
    return SpirometryEvidenceReceipt(
        extraction=extraction,
        curves=tuple(curves),
        sessions=tuple(sessions),
        patterns=tuple(assess_pattern(session, reference) for session in sessions),
        discrepancies=tuple(discrepancies),
        execution=ExecutionIdentity(
            platform.python_version(), version("Pillow"), version("pypdfium2")
        ),
        analysis_configuration_sha256=digest(
            {
                "age_years": float(age_years),
                "supplemental_quality": supplemental_quality,
                "session_declarations": session_declarations,
                "reference": reference,
                "bronchodilator_comparable": bronchodilator_comparable,
            }
        ),
        supplemental_quality=supplemental_quality,
        session_declarations=session_declarations,
        reference=reference,
        bronchodilator=response,
        bronchodilator_comparable=bronchodilator_comparable,
        limitations=tuple(limitations),
    )
