"""Passive synthetic canaries through existing local application controls.

These checks establish logical compartment and content-lifecycle behaviour.
They do not qualify OS containment, network enforcement or physical erasure.
"""

from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from pathlib import Path

import pytest

from tools.privacy_assurance import RouteRequest, route, sanitise_diagnostic
from tools.retrieval_system import LexicalIndex, admitted_manifest, content_checksum


def test_synthetic_canary_compartments_correction_and_logical_deletion(tmp_path: Path) -> None:
    original = "FrontierSyntheticCanary20261220"
    replacement = "FrontierSyntheticReplacement20261220"
    manifest = deepcopy(admitted_manifest())
    manifest["compartment"] = "governed_private"
    for unit in manifest["units"]:
        unit["compartment"] = "governed_private"
    manifest["units"][0]["content"] = original
    manifest["units"][0]["checksum"] = content_checksum(original)
    private_path = tmp_path / "private.sqlite"
    with (
        closing(LexicalIndex(private_path, compartment="governed_private")) as private,
        closing(LexicalIndex(tmp_path / "public.sqlite", compartment="public")) as public,
    ):
        private.ingest(manifest)
        public.ingest(admitted_manifest())
        assert private.search(original)["results"]
        assert public.search(original)["results"] == []
        with pytest.raises(ValueError, match="persistent index compartment mismatch"):
            LexicalIndex(private_path, compartment="public")
        corrected = deepcopy(manifest["units"][0])
        corrected["version"] = "2.1"
        corrected["content"] = replacement
        corrected["checksum"] = content_checksum(replacement)
        private.correct(corrected)
        assert private.search(original)["results"] == []
        assert private.search(replacement)["results"]
        private.delete(corrected["id"])
        assert private.search(replacement)["results"] == []
        for canary in (original, replacement):
            assert canary not in str(private.lifecycle_receipt())
            assert canary not in str(public.deterministic_export())


def test_synthetic_diagnostic_canaries_are_removed() -> None:
    diagnostic = (
        "token=frontier-synthetic-secret MRN 87654321 "
        "frontier-canary@example.invalid /Users/synthetic/frontier-case.json"
    )
    rendered = sanitise_diagnostic(diagnostic)
    for canary in (
        "frontier-synthetic-secret",
        "87654321",
        "frontier-canary@example.invalid",
        "/Users/synthetic/frontier-case.json",
    ):
        assert canary not in rendered


@pytest.mark.parametrize("destination", ["model", "remote_log", "telemetry", "public_index"])
def test_local_declared_policy_denies_remote_routes(destination: str) -> None:
    decision = route(
        RouteRequest(
            classification="sensitive",
            mode="fully_local",
            destination=destination,
            network="off",
            telemetry="off",
            model_provenance_known=True,
        )
    )
    assert decision.allowed is False
