"""Render, capture and score the visual scorecard gallery (issue #23).

Steps (each writes only inside its exclusive output directory):
  python tests/gallery/scorecard.py render --output <new dir>
  python tests/gallery/scorecard.py capture --output <same dir> --deps <dir with node_modules>
  python tests/gallery/scorecard.py sheets --output <same dir>
  python tests/gallery/scorecard.py build --output <same dir> --scores <dir> --notes <md>
      --evidence <raw URL prefix> --target docs/release
Rendering imports this checkout's deepviz and refuses a dirty product tree. Capture
reuses the browser acceptance readiness hook, serves pinned runtimes from local
node_modules, blocks every other request and records errors per case.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import scorecard_fixtures as fixtures

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://deepviz-gallery.invalid"
RUNTIMES = (("echarts", "echarts", "dist/echarts.min.js"), ("antv", "@antv/g2", "dist/g2.min.js"))
DASHBOARD_VIEWPORTS = ((1280, 800), (1920, 1080))
CRITERIA = ("values", "title", "axis titles", "ticks", "legend", "kind essentials", "theme", "palette",
            "layout", "disclosure")
_TEXT_HOOK = """() => {
  window.__q1Text = [];
  for (const type of [window.CanvasRenderingContext2D, window.OffscreenCanvasRenderingContext2D]) {
    if (!type) continue;
    const original = type.prototype.fillText;
    type.prototype.fillText = function(...args) {
      window.__q1Text.push({text: String(args[0]), fill: String(this.fillStyle), alpha: this.globalAlpha});
      return Reflect.apply(original, this, args);
    };
  }
}"""
_MEASURE = """() => {
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return {x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height}; };
  const svgText = [...document.querySelectorAll('text')].map(el => {
    const s = getComputedStyle(el); return {text: el.textContent, fill: s.fill, alpha: Number(s.fillOpacity) *
      Number(s.opacity)}; });
  const broken = [];
  for (const cell of document.querySelectorAll('th, td')) {
    for (const match of cell.textContent.matchAll(/\\S+/g)) {
      const node = [...cell.childNodes].find(n => n.nodeType === 3);
      if (!node || match.index + match[0].length > node.length) continue;
      const range = document.createRange(); range.setStart(node, match.index);
      range.setEnd(node, match.index + match[0].length);
      const lines = new Set([...range.getClientRects()].map(r => Math.round(r.top)));
      if (lines.size > 1) broken.push(match[0]);
    }
  }
  const parts = ['h1', 'figure', 'main h2', '#chart-0'].map(s => box(document.querySelector(s))).filter(Boolean);
  return {overflow_x: document.documentElement.scrollWidth - innerWidth, svg_text: svgText,
    canvas_text: window.__q1Text || [], broken_words: broken, chart_box: box(document.querySelector('#chart-0')),
    crop_bottom: Math.max(...parts.map(p => p.y + p.height)) + 8,
    panels: [...document.querySelectorAll('main > section')].map(box),
    page_height: document.documentElement.scrollHeight};
}"""


def _git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def _case_ids(engines: list[str], kinds: list[str]) -> list[dict[str, Any]]:
    cases = [{"id": f"{engine}-{kind}-{theme}-{size}", "engine": engine, "kind": kind, "theme": theme, "size": size,
              "width": width}
             for engine in engines for kind in kinds for theme in fixtures.THEMES
             for size, width in (("spec", fixtures.SPEC_SIZE[0]), ("narrow", fixtures.NARROW_WIDTH))]
    cases += [{"id": f"{engine}-dashboard-{theme}", "engine": engine, "kind": "dashboard", "theme": theme,
               "size": "dashboard", "width": fixtures.DASHBOARD_SIZE[0]}
              for engine in engines for theme in fixtures.THEMES]
    return cases


def oracle_check(kind: str, spec: dict[str, Any], records: list[dict[str, Any]]) -> str:
    """Compare normalized manifest records with the independent fixture oracle."""
    expected = fixtures.expected(kind)
    if "totals" in expected:
        actual = {row[spec["x"]]: row[spec["y"]] for row in records}
        return "ok" if actual == expected["totals"] else f"totals differ: {actual}"
    if "five_number" in expected:
        counts: dict[str, int] = {}
        for row in records:
            counts[row[spec["x"]]] = counts.get(row[spec["x"]], 0) + 1
        return "ok" if counts == expected["count"] else f"counts differ: {counts}"
    size = expected.get("records", expected.get("count", expected.get("cells", 1)))
    return "ok" if len(records) == size else f"{len(records)} records, expected {size}"


def render_all(output: Path, engines: list[str], kinds: list[str]) -> int:
    if _git("status", "--porcelain", "--", "python/deepviz/src", "schemas"):
        raise SystemExit("Product source differs from HEAD; render only committed code")
    import deepviz
    from deepviz.render import render

    if not Path(deepviz.__file__ or "").resolve().is_relative_to(ROOT):
        raise SystemExit(f"deepviz imported outside this checkout: {deepviz.__file__}")
    output.mkdir(parents=True, exist_ok=False)
    fixture_file = Path(fixtures.__file__).read_bytes()
    manifest: dict[str, Any] = {"source_commit": _git("rev-parse", "HEAD"), "python": sys.version,
                                "fixtures_sha1": _git("hash-object", fixtures.__file__),
                                "fixtures_bytes": len(fixture_file), "items": []}
    for case in _case_ids(engines, kinds):
        if case["kind"] == "dashboard":
            data, spec = fixtures.dashboard_case(case["theme"])
        else:
            data, spec = fixtures.chart_case(case["kind"], case["theme"], case["width"])
        started = time.perf_counter()
        try:
            artifact = render(data, spec, engine=case["engine"], output_dir=output / case["id"])
        except Exception as error:  # a failed render is a scored defect, never a skip
            manifest["items"].append({**case, "spec": spec, "error": f"{type(error).__name__}: {error}"})
            continue
        folder = Path(artifact.paths[0]).parent
        native = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        checks = [oracle_check(chart["requested_kind"], chart["spec"], chart["records"])
                  for chart in native["charts"]] if case["kind"] != "dashboard" else []
        manifest["items"].append({**case, "spec": spec, "dir": folder.relative_to(output).as_posix(),
                                  "files": sorted(Path(p).name for p in artifact.paths),
                                  "input_count": artifact.input_count, "output_count": artifact.output_count,
                                  "strategy": artifact.strategy, "warnings": artifact.warnings,
                                  "rendered_kinds": [c["rendered_kind"] for c in native["charts"]],
                                  "oracle": checks, "render_ms": round((time.perf_counter() - started) * 1000)})
    (output / "renders.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    failed = [item["id"] for item in manifest["items"] if "error" in item or any(c != "ok" for c in item["oracle"])]
    print(json.dumps({"items": len(manifest["items"]), "failed": failed}))
    return 1 if failed else 0


def _observe_script() -> str:
    path = ROOT / "python/deepviz/tests/test_browser_acceptance.py"
    spec = importlib.util.spec_from_file_location("deepviz_browser_acceptance", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return str(module._OBSERVE)


def capture_all(output: Path, deps: Path, only: list[str]) -> int:
    from playwright.sync_api import sync_playwright

    renders = json.loads((output / "renders.json").read_text(encoding="utf-8"))
    runtimes = {}
    for engine, package, asset in RUNTIMES:
        version = json.loads((deps / "node_modules" / package / "package.json").read_text(encoding="utf-8"))["version"]
        runtimes[f"https://cdn.jsdelivr.net/npm/{package}@{version}/{asset}"] = (
            engine, (deps / "node_modules" / package / asset).read_bytes())
    observe, shots, results = _observe_script(), output / "shots", []
    shots.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for item in renders["items"]:
            if "error" in item or (only and not any(item["id"].startswith(prefix) for prefix in only)):
                continue
            viewports = DASHBOARD_VIEWPORTS if item["kind"] == "dashboard" else ((item["width"] + 40, 900),)
            for width, height in viewports:
                results.append(_capture(browser, output, item, width, height, observe, runtimes, shots))
                print(results[-1]["shot"], results[-1]["status"], flush=True)
        version = browser.version
        browser.close()
    captures_file = output / "captures.json"  # batches (--only) merge into one file
    previous = json.loads(captures_file.read_text(encoding="utf-8"))["captures"] if captures_file.exists() else []
    fresh = {result["shot"] for result in results}
    merged = [capture for capture in previous if capture["shot"] not in fresh] + results
    captures_file.write_text(json.dumps({"chromium": version, "captures": merged}, indent=2), encoding="utf-8")
    return int(any(result["status"] != "ok" for result in results))


def _capture(browser: Any, output: Path, item: dict[str, Any], width: int, height: int, observe: str,
             runtimes: dict[str, tuple[str, bytes]], shots: Path) -> dict[str, Any]:
    folder = output / item["dir"]
    context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1,
                                  locale="en-US", timezone_id="UTC", service_workers="block")
    context.set_offline(True)
    context.add_init_script(f"({observe})();")
    context.add_init_script(f"({_TEXT_HOOK})();")
    seen: dict[str, Any] = {"console_errors": [], "page_errors": [], "failed_requests": [], "runtime_requests": []}

    def route(request_route: Any) -> None:
        url = request_route.request.url
        name = url.removeprefix(f"{ORIGIN}/")
        if url.startswith(f"{ORIGIN}/") and "/" not in name and (folder / name).is_file():
            kind = {"html": "text/html", "svg": "image/svg+xml", "png": "image/png"}.get(name.rsplit(".", 1)[-1])
            request_route.fulfill(body=(folder / name).read_bytes(), content_type=kind or "application/octet-stream")
        elif url in runtimes:
            seen["runtime_requests"].append(url)
            request_route.fulfill(body=runtimes[url][1], content_type="application/javascript")
        elif url == f"{ORIGIN}/favicon.ico":
            request_route.fulfill(status=204)
        else:
            seen["failed_requests"].append(url)
            request_route.abort("blockedbyclient")

    context.route("**/*", route)
    page = context.new_page()
    page.on("pageerror", lambda error: seen["page_errors"].append(str(error)))
    page.on("console", lambda message: seen["console_errors"].append(message.text) if message.type == "error" else None)
    started = time.perf_counter()
    suffix = f"-{width}" if item["kind"] == "dashboard" else ""
    shot = shots / f"{item['id']}{suffix}.png"
    try:
        page.goto(f"{ORIGIN}/chart.html", wait_until="load")
        if page.evaluate("!!window.deepvizReady && typeof window.deepvizReady.then === 'function'"):
            page.wait_for_function("window.__deepvizAcceptance.status !== 'pending'", timeout=20000)
            seen["readiness"] = page.evaluate("window.__deepvizAcceptance.status")
        else:
            seen["readiness"] = "static-image" if page.evaluate(
                "[...document.images].every(i => i.complete && i.naturalWidth > 0)") else "image-not-loaded"
        page.evaluate("document.fonts.ready.then(() => new Promise(r => requestAnimationFrame(() => "
                      "requestAnimationFrame(r))))")
        seen["render_error"] = page.evaluate("document.body.dataset.renderError || null")
        page.screenshot(path=str(shot), full_page=True, animations="disabled")
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        seen.update(page.evaluate(_MEASURE))
        if item["engine"] == "vega":
            page.goto(f"{ORIGIN}/chart.svg", wait_until="load")
            seen["svg_text"] = page.evaluate(_MEASURE)["svg_text"]
    except Exception as error:
        seen["capture_error"] = f"{type(error).__name__}: {error}"
    finally:
        context.close()
    bad = (seen["console_errors"] or seen["page_errors"] or seen["failed_requests"] or seen.get("capture_error")
           or seen.get("render_error") or seen.get("readiness") not in {"fulfilled", "static-image"})
    return {"id": item["id"], "viewport": [width, height], "shot": shot.relative_to(output).as_posix(),
            "status": "fail" if bad else "ok", "elapsed_ms": round((time.perf_counter() - started) * 1000), **seen}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("render", "capture", "sheets", "build"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--engine", action="append", choices=fixtures.ENGINES)
    parser.add_argument("--kind", action="append", choices=fixtures.KINDS)
    parser.add_argument("--only", action="append", default=[], help="capture: case id prefix; repeatable")
    parser.add_argument("--deps", type=Path, default=ROOT)
    parser.add_argument("--scores", type=Path)
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--evidence", default="")
    parser.add_argument("--target", type=Path, default=ROOT / "docs/release")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    if args.step == "render":
        return render_all(output, args.engine or list(fixtures.ENGINES), args.kind or list(fixtures.KINDS))
    if args.step == "capture":
        return capture_all(output, args.deps.resolve(), args.only)
    from scorecard_report import build, sheets

    if args.step == "sheets":
        return sheets(output)
    return build(output, args.scores, args.notes, args.evidence, args.target, CRITERIA)


if __name__ == "__main__":
    raise SystemExit(main())
