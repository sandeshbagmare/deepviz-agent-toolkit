"""Export the Python source of truth; --check is a read-only drift gate.

By default the canonical ``schemas/chart-spec.schema.json`` and its source-tree
package copy ``python/deepviz/src/deepviz/resources/chart-spec.schema.json``
are written/checked together. Wheels ship the canonical file (pyproject
force-include); the copy serves source checkouts and editable installs.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from deepviz.models import ChartSpec

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUTS = (
    ROOT / "schemas" / "chart-spec.schema.json",
    ROOT / "python" / "deepviz" / "src" / "deepviz" / "resources" / "chart-spec.schema.json",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write/check only this path instead of the defaults")
    parser.add_argument("--check", action="store_true", help="Fail on missing/stale schema without writing")
    args = parser.parse_args()
    import json

    content = json.dumps(ChartSpec.model_json_schema(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    outputs = (args.output,) if args.output is not None else DEFAULT_OUTPUTS
    if args.check:
        stale = [path for path in outputs if not path.is_file() or path.read_text(encoding="utf-8") != content]
        for path in stale:
            print(f"Schema missing or stale: {path}; run python scripts/export_schema.py")
        if stale:
            return 1
        for path in outputs:
            print(f"Schema matches Python contract: {path}")
        return 0
    for path in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"Exported {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
