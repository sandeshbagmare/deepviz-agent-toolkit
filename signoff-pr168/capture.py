"""Q1 evidence harness; never merge this branch into product history."""
from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import types
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path.cwd().resolve()
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
STARTED = time.perf_counter()
PROOF: dict = {
    "source_sha": os.environ["SOURCE_SHA"],
    "before_recommendation_sha": os.environ["BEFORE_SHA"],
    "original_reviewed_head": os.environ["ORIGINAL_HEAD"],
    "evidence_workflow_sha": os.environ["GITHUB_SHA"],
    "run_id": os.environ["GITHUB_RUN_ID"],
    "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
    "session": os.environ["QA_SESSION"],
    "started_utc": datetime.now(timezone.utc).isoformat(),
    "command": shlex.join(sys.orig_argv),
    "python": sys.version,
    "source_hashes": {},
    "recommendation_checks": [],
    "captures": [],
    "commands": [],
    "exit_code": 1,
}


def dump(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def run_check(args: list[str], log: str) -> None:
    start = time.perf_counter()
    result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, check=False)
    (OUT / log).write_text(result.stdout + result.stderr, encoding="utf-8")
    PROOF["commands"].append({"command": shlex.join(args), "exit_code": result.returncode,
                              "elapsed_seconds": time.perf_counter() - start, "log": log})
    print(result.stdout, flush=True)
    print(result.stderr, flush=True)
    assert result.returncode == 0, (args, result.returncode)


def ratio(foreground: object, background: object) -> float:
    from matplotlib.colors import to_rgb

    def luminance(color: object) -> float:
        rgb = to_rgb(color)
        rgb = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
        return sum(v * weight for v, weight in zip(rgb, (0.2126, 0.7152, 0.0722), strict=True))

    values = sorted((luminance(foreground), luminance(background)))
    return (values[1] + 0.05) / (values[0] + 0.05)


def main() -> None:
    assert "PYTHONPATH" not in os.environ
    assert git("rev-parse", "HEAD").decode().strip() == PROOF["source_sha"]
    assert not OUT.is_relative_to(ROOT)
    import deepviz
    from deepviz.models import ChartSpec
    from deepviz.normalize import normalize

    recommendation = importlib.import_module("deepviz.recommend")
    renderer = importlib.import_module("deepviz.render")
    engines = importlib.import_module("deepviz.engines")
    for name in ("recommend", "render", "engines", "models", "normalize"):
        module = importlib.import_module("deepviz." + name)
        source = Path(module.__file__).resolve()
        assert source.is_relative_to(ROOT / "python/deepviz/src/deepviz")
        relative = source.relative_to(ROOT).as_posix()
        content = git("show", f'{PROOF["source_sha"]}:{relative}')
        assert source.read_bytes() == content, relative
        assert content == git("show", f'{PROOF["original_reviewed_head"]}:{relative}')
        PROOF["source_hashes"][name] = {"path": str(source), "sha256": hashlib.sha256(content).hexdigest()}
    PROOF["package_path"] = deepviz.__file__
    PROOF["versions"] = {name: importlib.metadata.version(name)
                         for name in ("matplotlib", "numpy", "pydantic", "playwright", "pillow")}
    relative = "python/deepviz/src/deepviz/recommend.py"
    before_source = git("show", f'{PROOF["before_recommendation_sha"]}:{relative}')
    before_path = OUT / "before-recommend.py"
    before_path.write_bytes(before_source)
    before = types.ModuleType("deepviz._q1_before_recommend")
    before.__package__ = "deepviz"
    before.__file__ = str(before_path)
    exec(compile(before_source, str(before_path), "exec"), before.__dict__)
    PROOF["before_module"] = {"name": before.__name__, "package": before.__package__,
                              "source_sha256": hashlib.sha256(before_source).hexdigest(),
                              "method": "git show baseline recommend.py; separate module; AFTER model and renderer"}
    rows = [{"order_id": 1000 + i, "region": ("North", "South", "East", "West")[i % 4],
             "revenue": round(20 + (i * 37) % 90 + i * 0.5, 2), "latency_ms": 80 + (i * 53) % 400}
            for i in range(40)]
    original = Path(__file__).parent / "reviewer-baseline/after/manifest.json"
    assert rows == json.loads(original.read_text())["charts"][0]["records"]
    dump(OUT / "input-data.json", rows)
    observed = recommendation.profile(normalize(rows, ChartSpec(kind="table", aggregation="sample", max_points=200)))
    dump(OUT / "profile.json", observed)
    recs = {"before": before.recommend(observed, "trend"), "after": recommendation.recommend(observed, "trend")}
    for stage, expected in (("before", ("line", "revenue", "latency_ms")),
                            ("after", ("line", "order_id", "revenue"))):
        spec = recs[stage]["spec"]
        assert (spec["kind"], spec["x"], spec["y"]) == expected
        assert recs[stage]["engine"] == "matplotlib"
    dump(OUT / "recommendations.json", recs)
    for id_first in (True, False):
        ordered = rows if id_first else [{k: row[k] for k in ("region", "revenue", "latency_ms", "order_id")}
                                        for row in rows]
        dated = [{**row, "date": f"2026-02-{i % 28 + 1:02d}"} for i, row in enumerate(ordered)]
        for name, data, goal, expected in (
            ("relationship", ordered, "relationship", ("scatter", "revenue", "latency_ms")),
            ("date", dated, "trend", ("line", "date", "revenue")),
        ):
            profile = recommendation.profile(normalize(data, ChartSpec(kind="table", aggregation="sample", max_points=200)))
            prior, current = before.recommend(profile, goal), recommendation.recommend(profile, goal)
            assert prior == current
            spec = current["spec"]
            assert (spec["kind"], spec["x"], spec["y"]) == expected
            PROOF["recommendation_checks"].append({"case": name, "id_first": id_first,
                                                  "before": prior, "after": current, "status": "PASS"})
    run_check([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--basetemp",
               str(OUT / "pytest-temp"), "--junitxml=" + str(OUT / "focused-junit.xml"),
               "python/deepviz/tests/test_v1_core_recommend.py",
               "python/deepviz/tests/test_v1_core_recommend_fallbacks.py"], "focused-tests.txt")

    original_figure = renderer.matplotlib_figure
    active: dict = {}

    def audit_figure(charts: list, dashboard: object = None) -> tuple:
        fig, notes = original_figure(charts, dashboard)
        fig.canvas.draw()
        records, spec = charts[0]
        assert records == rows
        assert len(fig.axes) == 1 and len(fig.axes[0].lines) == 1
        axis = fig.axes[0]
        line = axis.lines[0]
        expected_x = [row[spec.x] for row in rows]
        expected_y = [row[spec.y] for row in rows]
        assert list(line.get_xdata()) == expected_x
        assert list(line.get_ydata()) == expected_y
        assert axis.get_xlabel() == spec.x and axis.get_ylabel() == spec.y
        assert axis.get_title() == spec.title and axis.get_legend() is None
        assert line.get_marker() != "None" and line.get_color() == engines.PALETTE[0]
        canvas = fig.canvas.get_renderer()
        texts = [axis.title, axis.xaxis.label, axis.yaxis.label, *axis.get_xticklabels(), *axis.get_yticklabels()]
        bounds = []
        for text in texts:
            if text.get_visible() and text.get_text():
                box = text.get_window_extent(canvas)
                bounds.append({"text": text.get_text(), "bounds": list(box.bounds),
                               "contrast": ratio(text.get_color(), axis.get_facecolor()),
                               "inside_canvas": bool(box.x0 >= -0.5 and box.y0 >= -0.5 and
                                                     box.x1 <= spec.width + 0.5 and box.y1 <= spec.height + 0.5)})
        assert min(item["contrast"] for item in bounds) >= 4.5
        active.update({"oracle": {"status": "PASS", "record_count": len(records), "marks": len(expected_x),
                                  "x_field": spec.x, "y_field": spec.y, "x": expected_x, "y": expected_y,
                                  "axis_labels": [axis.get_xlabel(), axis.get_ylabel()],
                                  "legend": None, "line_color": line.get_color(), "marker": line.get_marker(),
                                  "text_bounds": bounds, "notes": notes}})
        return fig, notes

    renderer.matplotlib_figure = audit_figure
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        PROOF["browser_version"] = browser.version
        try:
            for stage in ("before", "after"):
                for theme in ("light", "dark"):
                    for width in (900, 240):
                        start = time.perf_counter()
                        case = f"{stage}-{theme}-{width}"
                        target = OUT / case
                        target.mkdir()
                        spec = ChartSpec.model_validate({**recs[stage]["spec"], "width": width,
                                                         "height": 520, "theme": theme})
                        active.clear()
                        artifact = renderer.render(rows, spec, engine=recs[stage]["engine"], output_dir=target)
                        folder = Path(artifact.paths[0]).parent
                        for path in folder.iterdir():
                            shutil.move(str(path), target / path.name)
                        folder.rmdir()
                        manifest = json.loads((target / "manifest.json").read_text())
                        assert manifest["charts"][0]["records"] == rows
                        assert manifest["charts"][0]["spec"] == spec.model_dump()
                        assert (artifact.input_count, artifact.output_count, artifact.strategy) == (40, 40, "none")
                        assert not manifest["warnings"]
                        item = {"id": case, "stage": stage, "theme": theme, "viewport": [width, 520],
                                "recommendation_source": PROOF["before_recommendation_sha"] if stage == "before" else PROOF["source_sha"],
                                "model_renderer_source": PROOF["source_sha"], "spec": spec.model_dump(), **active}
                        context = browser.new_context(viewport={"width": width, "height": 520}, device_scale_factor=1)
                        page = context.new_page()
                        errors: list[str] = []
                        external: list[str] = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                        context.route("http://**/*", lambda route: (external.append(route.request.url), route.abort()))
                        context.route("https://**/*", lambda route: (external.append(route.request.url), route.abort()))
                        page.goto((target / "chart.svg").as_uri())
                        page.screenshot(path=str(target / "svg-browser.png"))
                        page.goto((target / "chart.html").as_uri())
                        page.wait_for_function("Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)")
                        dom = page.evaluate("""() => ({
                          headers: [...document.querySelectorAll('thead th')].map(e => e.textContent),
                          rows: [...document.querySelectorAll('tbody tr')].map(r => [...r.querySelectorAll('td')].map(e => e.textContent)),
                          scrollWidth: document.documentElement.scrollWidth, viewport: innerWidth,
                          detailsOpen: document.querySelector('details').open,
                          heading: document.querySelector('h1').textContent,
                          headingHidden: document.querySelector('h1').classList.contains('dv-sr-only'),
                          image: {width: document.images[0].naturalWidth, height: document.images[0].naturalHeight},
                          bodyBackground: getComputedStyle(document.body).backgroundColor,
                          bodyText: getComputedStyle(document.body).color,
                          summaryText: getComputedStyle(document.querySelector('summary')).color
                        })""")
                        # D-012: View data contains plotted fields; the manifest keeps every source field.
                        view_fields = [key for key in rows[0] if key in (spec.x, spec.y)]
                        assert dom["headers"] == view_fields
                        assert dom["rows"] == [[str(row[key]) for key in view_fields] for row in rows]
                        assert dom["scrollWidth"] == width and not dom["detailsOpen"]
                        assert dom["headingHidden"] and dom["heading"] == spec.title
                        page.screenshot(path=str(target / "html-browser.png"))
                        page.screenshot(path=str(target / "html-full.png"), full_page=True)
                        page.locator("summary").click()
                        assert page.locator("details").get_attribute("open") is not None
                        item.update({"html": dom, "browser_errors": errors, "external_requests": external,
                                     "table_openable": True, "elapsed_seconds": time.perf_counter() - start})
                        assert not errors and not external
                        context.close()
                        item["pngs"] = []
                        for image in sorted(target.glob("*.png")):
                            with Image.open(image) as opened:
                                dimensions = list(opened.size)
                                opened.verify()
                            assert dimensions[0] <= 1600 and image.stat().st_size < 300_000
                            if image.name != "html-full.png":
                                assert dimensions == [width, 520]
                            item["pngs"].append({"path": image.relative_to(OUT).as_posix(), "dimensions": dimensions,
                                                 "bytes": image.stat().st_size,
                                                 "sha256": hashlib.sha256(image.read_bytes()).hexdigest()})
                        PROOF["captures"].append(item)
                        dump(OUT / "provenance.json", PROOF)
                        print(case, "PASS: 40 exact marks, 40 records, source-generated spec, PNG/SVG/HTML", flush=True)
        finally:
            browser.close()
            renderer.matplotlib_figure = original_figure
    assert len(PROOF["captures"]) == 8
    PROOF["exit_code"] = 0


try:
    main()
finally:
    PROOF["elapsed_seconds"] = time.perf_counter() - STARTED
    PROOF["finished_utc"] = datetime.now(timezone.utc).isoformat()
    dump(OUT / "provenance.json", PROOF)
