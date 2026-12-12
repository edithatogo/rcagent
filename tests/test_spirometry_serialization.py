from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from adapters.spirometry_evidence.serialization import canonical_json, digest, json_value


def test_dataclasses_have_deterministic_json_and_order_independent_mapping_digest() -> None:
    @dataclass(frozen=True)
    class Example:
        value: tuple[float, ...]
        missing: None = None

    assert json_value(Example((0.0, 1.0))) == {"value": [0.0, 1.0], "missing": None}
    assert canonical_json({"b": True, "a": "synthetic"}) == '{"a": "synthetic", "b": true}'
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})
    assert digest({"a": 1}) != digest({"a": 2})


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_non_finite_receipt_values_are_rejected(value: float) -> None:
    with pytest.raises(ValueError, match="numbers must be finite"):
        canonical_json({"curve": [value]})


@pytest.mark.parametrize("value", [Path("not-exported"), object(), {1: "not a string key"}])
def test_arbitrary_objects_do_not_become_strings_in_receipts(value: object) -> None:
    with pytest.raises(ValueError, match="unsupported value"):
        canonical_json(value)


def test_recursive_input_is_rejected_at_a_bounded_depth() -> None:
    value: list[object] = []
    value.append(value)
    with pytest.raises(ValueError, match="nesting exceeds"):
        canonical_json(value)
