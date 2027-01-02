"""Tests for Track 18 CM05 bounded SBGN Process Description validator."""

from __future__ import annotations

import copy
import math

import pytest

from tools.json_shapes import is_array
from tools.sbgn_process_map import (
    MODEL_ID,
    SBGN_EDITION,
    SBGN_LANGUAGE,
    SCHEMA_VERSION,
    evaluate_sbgn_process_map,
)


def _rows(payload: dict[str, object], key: str) -> list[object]:
    raw = payload[key]
    assert is_array(raw)
    return raw


def _base_map() -> dict[str, object]:
    """Return a valid synthetic SBGN-PD phosphorylation reaction fixture."""
    return {
        "schema_version": SCHEMA_VERSION,
        "fixture_id": "kinase-reaction-v1",
        "model_id": MODEL_ID,
        "sbgn_language": SBGN_LANGUAGE,
        "sbgn_edition": SBGN_EDITION,
        "compartments": [
            {
                "compartment_id": "comp:cytosol",
                "label": "Cytosol",
                "source_refs": ["src:sbgn-pd-l1v2"],
            }
        ],
        "entities": [
            {
                "entity_id": "ent:substrate_unphos",
                "label": "Substrate X",
                "glyph_class": "macromolecule",
                "compartment_id": "comp:cytosol",
                "state_variables": ["u"],
                "source_refs": ["src:pathway-1"],
            },
            {
                "entity_id": "ent:atp",
                "label": "ATP",
                "glyph_class": "simple_chemical",
                "compartment_id": "comp:cytosol",
                "state_variables": [],
                "source_refs": ["src:pathway-1"],
            },
            {
                "entity_id": "ent:substrate_phos",
                "label": "Substrate X-P",
                "glyph_class": "macromolecule",
                "compartment_id": "comp:cytosol",
                "state_variables": ["P"],
                "source_refs": ["src:pathway-1"],
            },
            {
                "entity_id": "ent:adp",
                "label": "ADP",
                "glyph_class": "simple_chemical",
                "compartment_id": "comp:cytosol",
                "state_variables": [],
                "source_refs": ["src:pathway-1"],
            },
            {
                "entity_id": "ent:kinase_a",
                "label": "Kinase A",
                "glyph_class": "macromolecule",
                "compartment_id": "comp:cytosol",
                "state_variables": [],
                "source_refs": ["src:enzyme-1"],
            },
        ],
        "processes": [
            {
                "process_id": "proc:phosphorylation",
                "label": "Phosphorylation",
                "glyph_class": "process",
                "compartment_id": "comp:cytosol",
                "source_refs": ["src:pathway-1"],
            }
        ],
        "arcs": [
            {
                "arc_id": "arc:cons_sub",
                "arc_class": "consumption",
                "from_id": "ent:substrate_unphos",
                "to_id": "proc:phosphorylation",
                "stoichiometry": 1,
                "source_refs": ["src:pathway-1"],
            },
            {
                "arc_id": "arc:cons_atp",
                "arc_class": "consumption",
                "from_id": "ent:atp",
                "to_id": "proc:phosphorylation",
                "stoichiometry": None,
                "source_refs": ["src:pathway-1"],
            },
            {
                "arc_id": "arc:prod_sub_p",
                "arc_class": "production",
                "from_id": "proc:phosphorylation",
                "to_id": "ent:substrate_phos",
                "stoichiometry": 1,
                "source_refs": ["src:pathway-1"],
            },
            {
                "arc_id": "arc:prod_adp",
                "arc_class": "production",
                "from_id": "proc:phosphorylation",
                "to_id": "ent:adp",
                "stoichiometry": 1,
                "source_refs": ["src:pathway-1"],
            },
            {
                "arc_id": "arc:cat_kinase",
                "arc_class": "catalysis",
                "from_id": "ent:kinase_a",
                "to_id": "proc:phosphorylation",
                "stoichiometry": None,
                "source_refs": ["src:enzyme-1"],
            },
        ],
        "unsupported_glyphs": ["submap"],
        "limitations": ["Synthetic contract fixture; no kinetic simulation is performed."],
    }


def test_valid_sbgn_pd_summary_mermaid_and_table() -> None:
    result = evaluate_sbgn_process_map(_base_map())

    assert result["schema_version"] == SCHEMA_VERSION
    assert result["model_id"] == MODEL_ID
    assert result["sbgn_language"] == "SBGN-PD"
    assert result["sbgn_edition"] == "Level 1 Version 2.0"
    assert result["compartment_count"] == 1
    assert result["entity_count"] == 5
    assert result["process_count"] == 1
    assert result["arc_count"] == 5
    assert result["consumption_arc_count"] == 2
    assert result["production_arc_count"] == 2
    assert result["modulation_arc_count"] == 1
    assert result["unknown_stoichiometry_count"] == 1
    assert result["defaulted_to_one_count"] == 0
    assert result["unsupported_glyphs"] == ["submap"]
    assert result["unsupported_glyph_count"] == 1
    assert result["new_renderer_added"] is False
    assert result["simulation_performed"] is False
    assert result["kinetic_fitting_performed"] is False
    assert result["clinical_qualification"] == "none"

    mermaid = str(result["mermaid_source"])
    assert mermaid.startswith("flowchart LR\n")
    assert 'subgraph comp_cytosol["Cytosol"]' in mermaid
    assert "Phosphorylation" in mermaid
    assert "catalysis" in mermaid
    assert "n=unknown" in mermaid

    table = str(result["markdown_table"])
    assert "| Compartment ID | Label | Source refs |" in table
    assert "| Entity ID | Label | Class | Compartment | States | Source refs |" in table
    assert "| Process ID | Label | Class | Compartment | Source refs |" in table
    assert "| Arc ID | Class | From | To | Stoichiometry | Source refs |" in table
    assert "ent:kinase_a" in table
    assert "proc:phosphorylation" in table
    assert "unknown" in table


def test_permutation_invariance_and_non_mutation() -> None:
    original = _base_map()
    snapshot = copy.deepcopy(original)
    reordered = copy.deepcopy(original)
    _rows(reordered, "entities").reverse()
    _rows(reordered, "arcs").reverse()

    res_a = evaluate_sbgn_process_map(original)
    res_b = evaluate_sbgn_process_map(reordered)

    assert original == snapshot
    assert res_a["result_fingerprint"] == res_b["result_fingerprint"]
    assert res_a["mermaid_source"] == res_b["mermaid_source"]
    assert res_a["markdown_table"] == res_b["markdown_table"]


def test_process_with_null_compartment_renders_outside_subgraph() -> None:
    payload = _base_map()
    processes = _rows(payload, "processes")
    assert isinstance(processes[0], dict)
    processes[0]["compartment_id"] = None

    result = evaluate_sbgn_process_map(payload)

    assert result["process_count"] == 1
    assert "Phosphorylation" in str(result["mermaid_source"])
    assert "| proc:phosphorylation | Phosphorylation | process | — |" in str(
        result["markdown_table"]
    )


@pytest.mark.parametrize("bad_lang", ["SBGN-AF", "SBGN-ER", "biopax", ""])
def test_rejects_other_sbgn_languages(bad_lang: str) -> None:
    payload = _base_map()
    payload["sbgn_language"] = bad_lang

    with pytest.raises(ValueError, match="sbgn_language"):
        evaluate_sbgn_process_map(payload)


def test_rejects_bad_arc_directions() -> None:
    # consumption must go entity -> process
    rev_cons = _base_map()
    arcs_a = _rows(rev_cons, "arcs")
    assert isinstance(arcs_a[0], dict)
    arcs_a[0]["from_id"] = "proc:phosphorylation"
    arcs_a[0]["to_id"] = "ent:substrate_unphos"
    with pytest.raises(ValueError, match="consumption arc"):
        evaluate_sbgn_process_map(rev_cons)

    # production must go process -> entity
    rev_prod = _base_map()
    arcs_b = _rows(rev_prod, "arcs")
    assert isinstance(arcs_b[2], dict)
    arcs_b[2]["from_id"] = "ent:substrate_phos"
    arcs_b[2]["to_id"] = "proc:phosphorylation"
    with pytest.raises(ValueError, match="production arc"):
        evaluate_sbgn_process_map(rev_prod)

    # modulation/catalysis must go entity -> process
    rev_mod = _base_map()
    arcs_c = _rows(rev_mod, "arcs")
    assert isinstance(arcs_c[4], dict)
    arcs_c[4]["from_id"] = "proc:phosphorylation"
    arcs_c[4]["to_id"] = "ent:kinase_a"
    with pytest.raises(ValueError, match="catalysis arc"):
        evaluate_sbgn_process_map(rev_mod)


@pytest.mark.parametrize("bad_stoich", [True, 0, -1, math.nan, math.inf, "1"])
def test_rejects_invalid_stoichiometry_and_stoichiometry_on_modulation(
    bad_stoich: object,
) -> None:
    payload = _base_map()
    arcs = _rows(payload, "arcs")
    assert isinstance(arcs[0], dict)
    arcs[0]["stoichiometry"] = bad_stoich

    with pytest.raises(ValueError, match="stoichiometry"):
        evaluate_sbgn_process_map(payload)


def test_rejects_stoichiometry_on_modulation_arc() -> None:
    payload = _base_map()
    arcs = _rows(payload, "arcs")
    assert isinstance(arcs[4], dict)
    arcs[4]["stoichiometry"] = 1

    with pytest.raises(ValueError, match="cannot carry stoichiometry"):
        evaluate_sbgn_process_map(payload)


def test_rejects_unknown_compartment_and_duplicate_ids() -> None:
    bad_comp = _base_map()
    entities = _rows(bad_comp, "entities")
    assert isinstance(entities[0], dict)
    entities[0]["compartment_id"] = "comp:missing"
    with pytest.raises(ValueError, match="unknown compartment"):
        evaluate_sbgn_process_map(bad_comp)

    bad_proc_comp = _base_map()
    processes = _rows(bad_proc_comp, "processes")
    assert isinstance(processes[0], dict)
    processes[0]["compartment_id"] = "comp:missing"
    with pytest.raises(ValueError, match="unknown compartment"):
        evaluate_sbgn_process_map(bad_proc_comp)

    dup_comp = _base_map()
    comps = _rows(dup_comp, "compartments")
    comps.append(copy.deepcopy(comps[0]))
    with pytest.raises(ValueError, match="duplicate compartment_id"):
        evaluate_sbgn_process_map(dup_comp)

    dup_ent = _base_map()
    ents = _rows(dup_ent, "entities")
    ents.append(copy.deepcopy(ents[0]))
    with pytest.raises(ValueError, match="duplicate entity_id"):
        evaluate_sbgn_process_map(dup_ent)

    dup_proc = _base_map()
    procs = _rows(dup_proc, "processes")
    procs.append(copy.deepcopy(procs[0]))
    with pytest.raises(ValueError, match="duplicate process_id"):
        evaluate_sbgn_process_map(dup_proc)

    dup_arc = _base_map()
    arcs = _rows(dup_arc, "arcs")
    arcs.append(copy.deepcopy(arcs[0]))
    with pytest.raises(ValueError, match="duplicate arc_id"):
        evaluate_sbgn_process_map(dup_arc)


@pytest.mark.parametrize(
    "forbidden_key",
    [
        "simulation_rate",
        "ode_system",
        "kinetic_law",
        "parameter_fit",
        "steady_state",
        "clinical_recommendation",
        "drug_target_score",
    ],
)
def test_rejects_out_of_scope_simulation_and_clinical_keys(forbidden_key: str) -> None:
    payload = _base_map()
    payload[forbidden_key] = "not-allowed"

    with pytest.raises(ValueError, match="keys mismatch"):
        evaluate_sbgn_process_map(payload)


def test_rejects_header_id_class_and_endpoint_errors() -> None:
    bad_schema = _base_map()
    bad_schema["schema_version"] = "wrong"
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_sbgn_process_map(bad_schema)

    bad_fixture = _base_map()
    bad_fixture["fixture_id"] = "1bad!"
    with pytest.raises(ValueError, match="fixture_id"):
        evaluate_sbgn_process_map(bad_fixture)

    bad_model = _base_map()
    bad_model["model_id"] = "wrong"
    with pytest.raises(ValueError, match="model_id"):
        evaluate_sbgn_process_map(bad_model)

    bad_edition = _base_map()
    bad_edition["sbgn_edition"] = "Level 1 Version 1.0"
    with pytest.raises(ValueError, match="sbgn_edition"):
        evaluate_sbgn_process_map(bad_edition)

    bad_comp_id = _base_map()
    comps = _rows(bad_comp_id, "compartments")
    assert isinstance(comps[0], dict)
    comps[0]["compartment_id"] = "cytosol"
    with pytest.raises(ValueError, match="comp:<slug>"):
        evaluate_sbgn_process_map(bad_comp_id)

    bad_ent_id = _base_map()
    ents = _rows(bad_ent_id, "entities")
    assert isinstance(ents[0], dict)
    ents[0]["entity_id"] = "bad:1"
    with pytest.raises(ValueError, match="ent:<slug>"):
        evaluate_sbgn_process_map(bad_ent_id)

    bad_ent_cls = _base_map()
    ents_c = _rows(bad_ent_cls, "entities")
    assert isinstance(ents_c[0], dict)
    ents_c[0]["glyph_class"] = "unknown_glyph"
    with pytest.raises(ValueError, match="glyph_class"):
        evaluate_sbgn_process_map(bad_ent_cls)

    bad_proc_id = _base_map()
    procs = _rows(bad_proc_id, "processes")
    assert isinstance(procs[0], dict)
    procs[0]["process_id"] = "bad:1"
    with pytest.raises(ValueError, match="proc:<slug>"):
        evaluate_sbgn_process_map(bad_proc_id)

    bad_proc_cls = _base_map()
    procs_c = _rows(bad_proc_cls, "processes")
    assert isinstance(procs_c[0], dict)
    procs_c[0]["glyph_class"] = "unknown_proc"
    with pytest.raises(ValueError, match="glyph_class"):
        evaluate_sbgn_process_map(bad_proc_cls)

    bad_arc_id = _base_map()
    arcs_i = _rows(bad_arc_id, "arcs")
    assert isinstance(arcs_i[0], dict)
    arcs_i[0]["arc_id"] = "bad:1"
    with pytest.raises(ValueError, match="arc:<slug>"):
        evaluate_sbgn_process_map(bad_arc_id)

    bad_arc_cls = _base_map()
    arcs_c = _rows(bad_arc_cls, "arcs")
    assert isinstance(arcs_c[0], dict)
    arcs_c[0]["arc_class"] = "logic"
    with pytest.raises(ValueError, match="arc_class"):
        evaluate_sbgn_process_map(bad_arc_cls)

    self_loop = _base_map()
    arcs_s = _rows(self_loop, "arcs")
    assert isinstance(arcs_s[0], dict)
    arcs_s[0]["to_id"] = "ent:substrate_unphos"
    with pytest.raises(ValueError, match="self-loop"):
        evaluate_sbgn_process_map(self_loop)

    unknown_from = _base_map()
    arcs_f = _rows(unknown_from, "arcs")
    assert isinstance(arcs_f[0], dict)
    arcs_f[0]["from_id"] = "ent:missing"
    with pytest.raises(ValueError, match="unknown"):
        evaluate_sbgn_process_map(unknown_from)

    unknown_to = _base_map()
    arcs_t = _rows(unknown_to, "arcs")
    assert isinstance(arcs_t[0], dict)
    arcs_t[0]["to_id"] = "proc:missing"
    with pytest.raises(ValueError, match="unknown"):
        evaluate_sbgn_process_map(unknown_to)

    empty_refs = _base_map()
    ents_r = _rows(empty_refs, "entities")
    assert isinstance(ents_r[0], dict)
    ents_r[0]["source_refs"] = []
    with pytest.raises(ValueError, match="non-empty list"):
        evaluate_sbgn_process_map(empty_refs)

    blank_label = _base_map()
    ents_l = _rows(blank_label, "entities")
    assert isinstance(ents_l[0], dict)
    ents_l[0]["label"] = "   "
    with pytest.raises(ValueError, match="non-empty string"):
        evaluate_sbgn_process_map(blank_label)

    non_list_comps = _base_map()
    non_list_comps["compartments"] = "nope"
    with pytest.raises(ValueError, match="must be a list"):
        evaluate_sbgn_process_map(non_list_comps)

    empty_ents = _base_map()
    empty_ents["entities"] = []
    with pytest.raises(ValueError, match="non-empty list"):
        evaluate_sbgn_process_map(empty_ents)

    empty_procs = _base_map()
    empty_procs["processes"] = []
    with pytest.raises(ValueError, match="non-empty list"):
        evaluate_sbgn_process_map(empty_procs)

    non_list_arcs = _base_map()
    non_list_arcs["arcs"] = "nope"
    with pytest.raises(ValueError, match="must be a list"):
        evaluate_sbgn_process_map(non_list_arcs)
