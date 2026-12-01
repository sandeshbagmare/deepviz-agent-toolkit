"""Render the Q1S PR #94 cases with the deepviz of the Q1S worktree; writes renders.json for capture.

Usage: python q1s_render.py <new output dir>
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q1s_cases as cases  # noqa: E402

WT = Path(r"C:\Users\bagma\dv-v1\wt\Q1S")


def _git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(WT), *args], text=True).strip()


def _check(spec: dict, records: list[dict], rows: list[dict]) -> str:
    x, y, color = spec.get("x"), spec.get("y"), spec.get("color")

    def key(row: dict) -> tuple:
        return str(row.get(x)), str(row.get(color)) if color else "", float(row.get(y))

    want, got = sorted(map(key, rows)), sorted(map(key, records))
    if want == got:
        return "ok"
    return f"differ: {len(got)} vs {len(want)} rows; first {next(((a, b) for a, b in zip(got, want) if a != b), None)}"


def main(output: Path) -> int:
    import deepviz
    from deepviz.render import render

    if not Path(deepviz.__file__).resolve().is_relative_to(WT):
        raise SystemExit(f"deepviz imported outside the Q1S worktree: {deepviz.__file__}")
    if _git("status", "--porcelain", "--untracked-files=no", "--", "python/deepviz/src", "schemas"):
        raise SystemExit("Product source differs from HEAD")
    output.mkdir(parents=True, exist_ok=False)
    plan = [(engine, case, theme, size, width) for engine in cases.ENGINES for case in cases.BUILDERS
            for theme in cases.THEMES for size, width in (("spec", cases.SPEC_SIZE[0]), ("narrow", cases.NARROW_WIDTH))]
    plan += [(engine, "dash4", theme, "dashboard", cases.DASHBOARD_SIZE[0])
             for engine in cases.ENGINES for theme in cases.THEMES]
    items = []
    for engine, case, theme, size, width in plan:
        case_id = f"{engine}-{case}-{theme}" + ("" if size == "dashboard" else f"-{size}")
        data, spec = cases.dashboard_case(theme) if size == "dashboard" else cases.chart_case(case, theme, width)
        item = {"id": case_id, "engine": engine, "case": case, "theme": theme, "size": size, "width": width,
                "kind": "dashboard" if size == "dashboard" else spec["kind"], "spec": spec}
        started = time.perf_counter()
        try:
            artifact = render(data, spec, engine=engine, output_dir=output / case_id)
        except Exception as error:  # a failed render is a finding, never a skip
            items.append({**item, "error": f"{type(error).__name__}: {error}"})
            continue
        folder = Path(artifact.paths[0]).parent
        native = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        sources = [data[name] for name in cases.BUILDERS] if size == "dashboard" else [data]
        try:
            oracle = [_check(chart["spec"], chart["records"], rows) for chart, rows in zip(native["charts"], sources)]
        except Exception as error:
            oracle = [f"oracle error {type(error).__name__}: {error}"]
        items.append({**item, "dir": folder.relative_to(output).as_posix(),
                      "files": sorted(Path(p).name for p in artifact.paths), "warnings": artifact.warnings,
                      "strategy": artifact.strategy, "input_count": artifact.input_count,
                      "output_count": artifact.output_count,
                      "rendered_kinds": [chart.get("rendered_kind") for chart in native["charts"]],
                      "oracle": oracle, "render_ms": round((time.perf_counter() - started) * 1000)})
    manifest = {"source_commit": _git("rev-parse", "HEAD"), "python": sys.version,
                "deepviz": str(Path(deepviz.__file__).resolve()), "items": items}
    (output / "renders.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    failed = [i["id"] for i in items if "error" in i or any(o != "ok" for o in i.get("oracle", []))]
    print(json.dumps({"commit": manifest["source_commit"], "items": len(items), "failed": failed}))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]).resolve()))
