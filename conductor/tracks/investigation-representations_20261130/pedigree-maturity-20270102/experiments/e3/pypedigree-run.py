"""Test-only public API adapter; requires the separately pinned MIT source tree."""
import json
from pathlib import Path
import sys

source, input_path, output_path = sys.argv[1:]
sys.path.insert(0, str(Path(source) / "src"))
from pypedigree import compute_layout, parse_fam_file, render_svg

pedigree = parse_fam_file(input_path)
individuals = list(pedigree.individuals())
people = [p for p in individuals if not p.is_phantom and not p.is_duplicate]


def original_id(family_id, person_id):
    """Use the comparator's explicit alias metadata; never parse an ID prefix."""
    family = pedigree.families[family_id]
    seen = set()
    while family.individuals[person_id].is_duplicate:
        if person_id in seen:
            raise ValueError("Comparator duplicate identity cycle")
        seen.add(person_id)
        person_id = family.individuals[person_id].duplicate_of
    return person_id


semantics = {
    "persons": [[p.family_id, p.sample_id] for p in people],
    "geneticEdges": [
        [p.family_id, original_id(p.family_id, parent), p.sample_id]
        for p in people
        for parent in (p.father_id, p.mother_id)
        if parent is not None and not pedigree.families[p.family_id].individuals[parent].is_phantom
    ],
    "findings": [
        [p.family_id, p.sample_id, {0: "unknown", 1: "absent", 2: "present"}[p.phenotype.value]]
        for p in people
    ],
    "positions": [
        {"familyId": family.family_id, "id": n.individual_id, "x": n.x, "y": n.y}
        for family in pedigree.families.values()
        for n in compute_layout(family).nodes
        if n.individual_id in family.individuals and not n.is_phantom and not n.is_duplicate
    ],
    "sourceGlyphIds": [p.sample_id for p in people],
    "extraPlaceholders": [p.sample_id for p in individuals if p.is_phantom],
    "layoutAliases": [{"familyId": p.family_id, "instanceId": p.sample_id, "subjectId": original_id(p.family_id, p.sample_id)} for p in individuals if p.is_duplicate],
    "scope": "Parsed source assertions; SVG glyph presence is scored separately."
}
output = Path(output_path)
output.mkdir(parents=True, exist_ok=True)
(output / "result.svg").write_text(render_svg(pedigree), encoding="utf-8")
(output / "semantics.json").write_text(json.dumps(semantics, indent=2) + "\n", encoding="utf-8")
