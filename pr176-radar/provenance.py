"""Record exact source/import/runtime provenance for the bounded #176 runner."""
import hashlib
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import deepviz.engines as engines

out = Path(sys.argv[1])
repo = Path.cwd()
runtime = repo / "node_modules/@antv/g2"
sources = sorted((repo / "python/deepviz/src/deepviz").glob("*.py"))
sources += sorted((repo / "python/deepviz/tests").glob("*r3*"))
source_hashes = {str(path.relative_to(repo)): hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in sources if path.is_file()}
metadata = {
    "source_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    "source_hashes": source_hashes,
    "import_file": engines.__file__,
    "import_sha256": hashlib.sha256(Path(engines.__file__).read_bytes()).hexdigest(),
    "python": sys.version,
    "platform": platform.platform(),
    "g2_version": json.loads((runtime / "package.json").read_text())["version"],
    "runtime_sha256": hashlib.sha256((runtime / "dist/g2.min.js").read_bytes()).hexdigest(),
    "node": subprocess.check_output(["node", "--version"], text=True).strip(),
    "playwright": json.loads((repo / "node_modules/playwright/package.json").read_text())["version"],
}
assert Path(engines.__file__).resolve() == repo / "python/deepviz/src/deepviz/engines.py"
assert metadata["g2_version"] == "5.4.8"
assert metadata["runtime_sha256"] == "7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412"
(out / "provenance.json").write_text(json.dumps(metadata, indent=2) + "\n")
for name in ("component/axis.js", "runtime/layout.js"):
    shutil.copy2(runtime / "esm" / name, out / (name.replace("/", "-") + ".txt"))
