"""Record the existing runtime dependencies; never install or fetch packages."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import sys

module_directory, output = map(lambda p: Path(p).resolve(), sys.argv[1:])
versions, files = {}, []
for name in ["mermaid", "@mermaid-js/core"]:
    package = module_directory / name
    versions[name] = json.loads((package / "package.json").read_text())["version"]
    for path in sorted(package.rglob("*")):
        if not path.is_file():
            continue
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        files.append({"path": str(path.relative_to(module_directory)),
                      "bytes": path.stat().st_size, "sha256": digest.hexdigest()})
record = {"recordedAt": datetime.now(timezone.utc).isoformat(),
          "moduleDirectory": str(module_directory), "versions": versions,
          "requiredVersionsMatch": versions == {"mermaid": "13.0.0", "@mermaid-js/core": "13.0.0"},
          "scope": "All files under the two exact peer/runtime packages; not a claim of whole-host or all-dev-dependency integrity.",
          "installationPerformed": False, "files": files}
with output.open("x") as stream:
    stream.write(json.dumps(record, indent=2) + "\n")
    stream.flush()
    os.fsync(stream.fileno())
fd = os.open(output.parent, os.O_RDONLY)
os.fsync(fd)
os.close(fd)
print(json.dumps({"files": len(files), "versions": versions, "requiredVersionsMatch": record["requiredVersionsMatch"]}))
if not record["requiredVersionsMatch"]:
    raise SystemExit(1)
