"""Write the reviewable slot list; this is neither a freeze nor a benchmark."""
from pathlib import Path
import json
import os
import random

root = Path(__file__).resolve().parent
strata = ["wide", "deep", "multiple-unions", "consanguineous", "mixed"]
slots = [
    {"id": f"{path}-{stratum}-{count}-{rep}", "kind": "render", "path": path,
     "stratum": stratum, "count": count, "repetition": rep}
    for rep in range(1, 4) for count in [10, 50, 200]
    for stratum in strata for path in ["canonical", "native"]
]
random.Random(20270102).shuffle(slots)
boundaries = [
    ("persons", "validate", "canonical", 200, "ARRAY_SIZE.*persons"),
    ("persons", "prepare", "native", 200, "ARRAY_SIZE.*persons"),
    ("parentages", "validate", "canonical", 400, "ARRAY_SIZE.*parentages"),
    ("parentages", "prepare", "native", 400, "ARRAY_SIZE.*parentages"),
    ("native-chars", "prepare", "native", 50000, "maxSourceLength|SOURCE_LIMIT|over the limit of 50000"),
    ("parser-chars", "parse", "canonical", 100000, "Source exceeds 100000 UTF-16 code units"),
    ("standalone-bytes", "standalone", "canonical", 262144, "Invalid or oversized standalone pedigree source"),
    ("json-bytes", "deserialize", "canonical", 1048576, "Canonical JSON must be bounded UTF-8 text"),
    ("parser-line", "parse", "canonical", 8192, "Line exceeds 8192 UTF-16 code units"),
    ("parser-lines", "parse", "canonical", 1200, "Source exceeds 1200 lines"),
]
for category, entry, path, limit, diagnostic in boundaries:
    for extra in [0, 1]:
        boundary = f"{category}-{limit + extra}"
        slots.append({"id": f"boundary-{entry}-{boundary}", "kind": "boundary", "path": path,
                      "entry": entry, "boundary": boundary,
                      "expected": "rejected" if extra else "admitted",
                      "diagnostic": diagnostic if extra else None})
pilot = [{"id": f"pilot-{path}-{stratum}-18-1", "kind": "render", "path": path,
          "stratum": stratum, "count": 18, "repetition": 1}
         for stratum in strata for path in ["canonical", "native"]]
assert len(slots) == len({slot["id"] for slot in slots}) == 110
plan = {"schemaVersion": 1, "studyId": "PM-T04-controlled-replication-20270102-r1",
        "status": "draft_plan_for_review; not_a_freeze_or_execution_authorization",
        "sourceRevision": "2cb726ef8a58882d651c032b64a408ca42aab49c",
        "sourceManifestSha256": "29dad0e937f3c0b85ddf6059be369d404e97a93b8c885046abcecf4486eb60f1",
        "processTimeoutMs": 30000,
        "budgets": {path: {"pipelineMs": 29763, "maxRssKiB": 111616}
                    for path in ["canonical", "native"]},
        "primarySlots": slots, "pilotSlots": pilot}
with (root / "planned-slots.json").open("x") as stream:
    stream.write(json.dumps(plan, indent=2) + "\n")
    stream.flush()
    os.fsync(stream.fileno())
fd = os.open(root, os.O_RDONLY)
os.fsync(fd)
os.close(fd)
print(json.dumps({"status": "draft_only", "primarySlots": len(slots), "pilotSlots": len(pilot)}))
