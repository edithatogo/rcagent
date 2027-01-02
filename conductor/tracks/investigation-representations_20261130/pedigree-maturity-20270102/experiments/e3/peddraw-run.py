"""Execute the unmodified standalone comparator and retain its parsed model."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import runpy
import sys

source, input_path, output_path = sys.argv[1:]
output = Path(output_path)
output.mkdir(parents=True, exist_ok=True)
sys.argv = [str(Path(source) / "ped_to_dot.py"), input_path]
captured = io.StringIO()
try:
    with redirect_stdout(captured):
        namespace = runpy.run_path(sys.argv[0], run_name="__main__")
finally:
    (output / "result.dot").write_text(captured.getvalue())
people = list(namespace["samples"].values())
semantics = {
    "persons": [[p.kindred_id, p.sample_id] for p in people],
    "geneticEdges": [[p.kindred_id, parent, p.sample_id] for p in people for parent in (p.paternal_id, p.maternal_id) if parent != "0"],
    "findings": [[p.kindred_id, p.sample_id, {0: "unknown", -9: "unknown", 1: "absent", 2: "present"}.get(p.affected_status, "unsupported")] for p in people],
    "sourceGlyphIds": [p.sample_id for p in people],
    "scope": "Unmodified script's parsed model; derived rendered graph and SVG are checked separately."
}
(output / "semantics.json").write_text(json.dumps(semantics, indent=2) + "\n")
