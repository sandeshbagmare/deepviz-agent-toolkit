"""Independent exact-source PR177 public Vega tests and bounded concat diagnostic."""
from __future__ import annotations

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from importlib import import_module, metadata
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from time import perf_counter
from xml.etree import ElementTree as ET

STARTED = perf_counter()
ROOT = Path.cwd().resolve()
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
FILES = (
    "python/deepviz/tests/test_v1_r1_line_legend.py",
    "python/deepviz/tests/test_backend_vega.py",
)
SELECTORS = (FILES[0], *(FILES[1] + "::" + name for name in (
    "test_iso_date_line_uses_temporal_spacing_instead_of_category_slots",
    "test_dark_theme_reaches_svg_background_axes_title_and_legend",
    "test_untrusted_title_field_and_category_are_inert_svg_text",
    "test_dashboard_normalizes_each_child_data_path_and_mapping_independently",
    "test_dashboard_native_children_recompile_and_preserve_independent_mapped_values",
    "test_every_kind_draws_literal_title_and_user_facing_axis_legend_titles[line]",
    "test_categorical_x_keeps_source_order_issue_76",
)))
proof: dict = {
    "source_sha": os.environ["PRODUCT_SHA"],
    "reviewer_session": os.environ["REVIEW_SESSION"],
    "evidence_sha": os.environ["GITHUB_SHA"],
    "run_id": os.environ["GITHUB_RUN_ID"],
    "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
    "python": sys.version,
    "pid": os.getpid(),
    "imports": {},
    "files": {},
    "exit_code": 1,
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


try:
    assert proof["source_sha"] == "db463383bd72cb75ac8ce4fbffd3fc71b1994f54"
    assert git("rev-parse", "HEAD").decode().strip() == proof["source_sha"]
    assert "PYTHONPATH" not in os.environ
    assert not OUT.is_relative_to(ROOT)
    source_paths = list(FILES)
    for name in ("tools", "mcp_server", "models", "normalize", "render", "engines", "recommend"):
        module = import_module("deepviz." + name)
        path = Path(module.__file__).resolve()
        assert path.is_relative_to(ROOT / "python/deepviz/src/deepviz"), str(path)
        proof["imports"][name] = str(path)
        source_paths.append(path.relative_to(ROOT).as_posix())
    for relative in source_paths:
        recorded = git("show", f"{proof['source_sha']}:{relative}")
        actual = (ROOT / relative).read_bytes()
        assert recorded == actual, relative
        proof["files"][relative] = {"sha256": hashlib.sha256(actual).hexdigest(), "bytes": len(actual)}
    proof["versions"] = {name: metadata.version(name) for name in (
        "pytest", "mcp", "langchain-core", "deepagents", "pydantic", "matplotlib", "vl-convert-python",
    )}
    (OUT / "source-sha.txt").write_text(proof["source_sha"] + "\n", encoding="utf-8")
    args = ["-q", "--strict-markers", "-p", "no:cacheprovider", "--basetemp",
            str(OUT / f"pytest-{proof['run_id']}-{proof['run_attempt']}"),
            "--junitxml=" + str(OUT / "focused.xml"), *SELECTORS]
    proof["command"] = "pytest.main(" + repr(args) + ")"
    proof["equivalent_cli"] = shlex.join([sys.executable, "-m", "pytest", *args])
    import pytest

    ran_at = perf_counter()
    with (OUT / "pytest.log").open("w", encoding="utf-8") as log, redirect_stdout(log), redirect_stderr(log):
        result = pytest.main(args)
    proof["pytest_exit"] = int(result)
    proof["pytest_wall_seconds"] = perf_counter() - ran_at
    print((OUT / "pytest.log").read_text(encoding="utf-8"), flush=True)
    assert result == 0, result
    report = ET.parse(OUT / "focused.xml").getroot()
    cases = list(report.iter("testcase"))
    counts = Counter(case.get("classname", "").rsplit(".", 1)[-1] for case in cases)
    assert counts == {"test_v1_r1_line_legend": 16, "test_backend_vega": 7}, counts
    assert len(cases) == 23
    assert len({(case.get("classname"), case.get("name")) for case in cases}) == 23
    assert all(all(case.find(tag) is None for tag in ("failure", "error", "skipped")) for case in cases)
    assert sum(case.get("name", "").startswith("test_public_vega_dashboard_does_not_split_the_line_legend[") for case in cases) == 4
    assert sum(case.get("name", "").startswith("test_legend_oracle_rejects_duplicate_or_misleading_painted_glyph[") for case in cases) == 4
    proof["cases"] = [case.attrib for case in cases]
    proof["junit_suites"] = [suite.attrib for suite in report.iter("testsuite")]
    proof["passed"] = 23
    proof["failed"] = proof["errors"] = proof["skipped"] = 0
    # Public input with two independent line sources; retain the actual painted result, not a native flag.
    from deepviz import render
    data = {"first": [{"x": "T1", "y": 1, "series": "Zeta"},
                      {"x": "T2", "y": 2, "series": "Zeta"}],
            "second": [{"x": "T1", "y": 3, "series": "Alpha"},
                       {"x": "T2", "y": 4, "series": "Alpha"}]}
    spec = {"kind": "dashboard", "theme": "dark", "x": "x", "y": "y", "color": "series",
            "aggregation": "none", "columns": 2, "width": 900, "height": 520,
            "charts": [{"kind": "line", "title": "First", "data_path": "first"},
                       {"kind": "line", "title": "Second", "data_path": "second"}]}
    artifact = render(data, spec, engine="vega", output_dir=OUT / "concat-probe")
    svg_path = next(Path(p) for p in artifact.paths if p.endswith("chart.svg"))
    svg = ET.parse(svg_path).getroot()
    def role(node, name):
        return [el for el in node.iter() if "role-" + name in el.get("class", "").split()]
    ns = "{http://www.w3.org/2000/svg}"
    legends = []
    for legend in role(svg, "legend"):
        labels = [t.text for group in role(legend, "legend-label") for t in group.iter(ns + "text")]
        symbols = [p.attrib for group in role(legend, "legend-symbol") for p in group.iter(ns + "path")]
        legends.append({"labels": labels, "symbols": symbols})
    lines = [p.attrib for group in role(svg, "mark") if "mark-line" in group.get("class", "").split()
             for p in group.iter(ns + "path")]
    mismatches = []
    for legend in legends:
        for name, symbol in zip(legend["labels"], legend["symbols"], strict=True):
            matching = [line for line in lines if line.get("aria-label", "").endswith("series: " + name)]
            assert len(matching) == 1
            if matching[0].get("stroke-dasharray", "") != symbol.get("stroke-dasharray", ""):
                mismatches.append({"series": name, "actual_line_dash": matching[0].get("stroke-dasharray", ""),
                                   "legend_dash": symbol.get("stroke-dasharray", "")})
    proof["concat_diagnostic"] = {"status": "FAIL" if mismatches else "PASS", "data": data, "spec": spec,
        "paths": artifact.paths, "input_count": artifact.input_count, "output_count": artifact.output_count,
        "legends": legends, "lines": lines, "mismatches": mismatches}
    print(json.dumps(proof["concat_diagnostic"], indent=2))
    for relative, record in proof["files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == record["sha256"], relative
    assert git("diff", "--name-only") == b""
    assert git("rev-parse", "HEAD").decode().strip() == proof["source_sha"]
    proof["exit_code"] = 1 if mismatches else 0
    if mismatches:
        raise AssertionError("Public dashboard legend dash differs from its plotted line: " + repr(mismatches))
finally:
    proof["elapsed_seconds"] = perf_counter() - STARTED
    (OUT / "provenance.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
