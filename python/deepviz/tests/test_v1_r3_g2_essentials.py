"""R3 Wave 1: G2 kind essentials from the chart rubric, observed in a real browser.

The pinned G2 5.4.8 runtime is served from a local node_modules through Node Playwright, as in
test_r45_antv_subnormal_heatmap.py. The module skips only when Node, Playwright/Chromium or
@antv/g2 is absent. Fixtures are realistic: many points, real shares and distributions.
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from deepviz.render import render

PROBE = Path(__file__).with_name("v1_r3_g2_probe.cjs")
CDN = "https://cdn.jsdelivr.net/npm/@antv/g2@5.4.8/dist/g2.min.js"
TEAMS = [("Analytics", 420), ("Platform", 310), ("Mobile", 180), ("Web", 150), ("Data science", 95),
         ("Security", 60), ("Design", 25), ("Legal", 8)]
SHARES = [("Chrome", 64.7), ("Safari", 18.6), ("Edge", 5.3), ("Firefox", 2.8), ("Samsung", 2.4), ("Other", 6.2)]
SCORES = [("Speed", 82), ("Reliability", 91), ("Comfort", 64), ("Safety", 88), ("Efficiency", 73), ("Price", 55)]
BACKGROUND = {"light": "#ffffff", "dark": "#171b26"}


def _petals() -> list[dict]:
    rng = random.Random(3)
    rows = []
    for species, (length, width) in {"setosa": (1.5, .25), "versicolor": (4.3, 1.3), "virginica": (5.6, 2.0)}.items():
        rows += [{"petal_length": round(rng.gauss(length, .4), 2), "petal_width": round(rng.gauss(width, .2), 2),
                  "species": species} for _ in range(50)]
    return rows


def _latencies() -> list[dict]:
    rng = random.Random(5)
    return [{"latency_ms": round(math.exp(rng.gauss(4.2, .45)), 1)} for _ in range(600)]


def _cases() -> dict[str, tuple[list[dict], dict]]:
    gauge = ([{"metric": "CPU load", "percent": 72}], {"kind": "gauge", "x": "metric", "y": "percent"})
    teams = [{"team": team, "storage_gb": value} for team, value in TEAMS]
    pie = ([{"browser": name, "share": value} for name, value in SHARES], {"kind": "pie", "x": "browser", "y": "share"})
    cases = {
        "gauge": gauge,
        "gauge-dark": (gauge[0], {**gauge[1], "theme": "dark"}),
        "gauge-narrow": (gauge[0], {**gauge[1], "width": 240, "height": 320}),
        "treemap": (teams, {"kind": "treemap", "x": "team", "y": "storage_gb"}),
        "treemap-dark": (teams, {"kind": "treemap", "x": "team", "y": "storage_gb", "theme": "dark"}),
        "sunburst": (teams, {"kind": "sunburst", "x": "team", "y": "storage_gb"}),
        "pie": pie,
        "pie-dark": (pie[0], {**pie[1], "theme": "dark"}),
        "radar": ([{"metric": name, "score": value} for name, value in SCORES],
                  {"kind": "radar", "x": "metric", "y": "score"}),
        "scatter": (_petals(), {"kind": "scatter", "x": "petal_length", "y": "petal_width", "color": "species"}),
        "histogram": (_latencies(), {"kind": "histogram", "x": "latency_ms"}),
    }
    return cases


def _tools() -> Path | None:
    repo = Path(__file__).resolve().parents[3]
    candidates = [Path(os.environ["DEEPVIZ_BROWSER_DEPS"])] if os.environ.get("DEEPVIZ_BROWSER_DEPS") else []
    candidates += [repo, Path(sys.executable).resolve().parents[2]]
    return next((directory for directory in candidates
                 if (directory / "node_modules/playwright/package.json").is_file()
                 and (directory / "node_modules/@antv/g2/dist/g2.min.js").is_file()), None)


@pytest.fixture(scope="module")
def observed(tmp_path_factory):
    tools = _tools()
    if shutil.which("node") is None or tools is None:
        pytest.skip("Real G2 browser checks need Node, Playwright/Chromium and @antv/g2 5.4.8; no install")
    root = tmp_path_factory.mktemp("g2-essentials")
    pages = {}
    for name, (rows, fields) in _cases().items():
        spec = {"title": "R3 " + name, "aggregation": "none", "width": 900, "height": 520, **fields}
        artifact = render(rows, spec, "antv", root / name)
        pages[name] = next(path for path in artifact.paths if path.endswith(".html"))
    (root / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    result = root / "observed.json"
    subprocess.run(["node", str(PROBE), str(root / "pages.json"), str(tools), str(result)],
                   check=True, timeout=600)
    return json.loads(result.read_text(encoding="utf-8"))["cases"]


def _chart(observed, name):
    case = observed[name]
    assert case.get("ready") == "resolved" and not case.get("harnessError"), case
    assert case["errors"] == [], case["errors"]
    assert case["requests"] == [CDN]
    return case["charts"][0], case["painted"]


def _texts(chart, *, labels: bool | None = None) -> list[dict]:
    """Visible, non-empty scene texts; labels=True keeps data labels, False keeps axes/legends."""
    texts = [text for text in chart["texts"] if text["visible"] and text["text"].strip()]
    if labels is None:
        return texts
    return [text for text in texts if ("label-layer" in text["classes"]) is labels]


def _inside(inner: dict, outer: dict, slack: float = 1) -> bool:
    return (inner["x"] >= outer["x"] - slack and inner["y"] >= outer["y"] - slack
            and inner["x"] + inner["width"] <= outer["x"] + outer["width"] + slack
            and inner["y"] + inner["height"] <= outer["y"] + outer["height"] + slack)


def _disjoint(a: dict, b: dict) -> bool:
    return (a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"]
            or a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"])


def _canvas(chart) -> dict:
    return {"x": 0, "y": 0, "width": chart["width"], "height": chart["height"]}


def _contrast(foreground: str, background: str) -> float:
    def luminance(color: str) -> float:
        rgb = [int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]

    low, high = sorted([luminance(foreground), luminance(background)])
    return (high + .05) / (low + .05)


def _hex(color: str | None) -> str:
    named = {"#000": "#000000", "#fff": "#ffffff", "black": "#000000", "white": "#ffffff"}
    assert isinstance(color, str) and color, color
    return named.get(color.lower(), color.lower())


@pytest.mark.parametrize("name", ["gauge", "gauge-dark", "gauge-narrow"])
def test_gauge_draws_its_value_and_its_scale(observed, name):
    chart, painted = _chart(observed, name)
    texts = {text["text"]: text for text in _texts(chart)}
    assert "72" in texts and "72" in painted, "The gauge value must be drawn as text"
    value = texts["72"]
    assert _inside(value["box"], _canvas(chart)), "The gauge value is clipped"
    assert _contrast(_hex(value["fill"]), BACKGROUND["dark" if "dark" in name else "light"]) >= 4.5
    scale = [text for text in texts if re.fullmatch(r"0\s*[–-]\s*100", text)]
    assert scale or {"0", "100"} <= texts.keys(), "The gauge must show its 0 to 100 scale"


@pytest.mark.parametrize("name", ["treemap", "treemap-dark"])
def test_treemap_tiles_carry_their_names(observed, name):
    chart, painted = _chart(observed, name)
    tiles = {mark["datum"]["x"]: mark for mark in chart["marks"] if mark["datum"]}
    assert set(tiles) == {team for team, _ in TEAMS}
    labels = {text["text"]: text for text in _texts(chart, labels=True)}
    wide = [team for team, tile in tiles.items() if tile["box"]["width"] >= 90]
    assert len(wide) >= 4
    assert all(team in labels and team in painted for team in wide), (sorted(labels), wide)
    for team, label in labels.items():
        assert team in tiles, f"Unexpected treemap label {team!r}"
        assert _inside(label["box"], tiles[team]["box"]), f"{team} label spills out of its tile"
        assert _contrast(_hex(label["fill"]), _hex(tiles[team]["fill"])) >= 4.5, team


@pytest.mark.parametrize("name,items", [("pie", SHARES), ("pie-dark", SHARES), ("sunburst", TEAMS)])
def test_pie_and_sunburst_label_every_major_slice(observed, name, items):
    chart, painted = _chart(observed, name)
    total = sum(value for _, value in items)
    major = [label for label, value in items if value / total >= .05]
    labels = _texts(chart, labels=True)
    drawn = " ".join(text["text"] for text in labels)
    assert all(label in drawn and any(label in text for text in painted) for label in major), (drawn, major)
    for index, label in enumerate(labels):
        assert _inside(label["box"], _canvas(chart)), f"{label['text']!r} is clipped"
        assert all(_disjoint(label["box"], other["box"]) for other in labels[index + 1:]), label["text"]
    background = BACKGROUND["dark" if "dark" in name else "light"]
    outside = [label for label in labels if not any(_inside(label["box"], mark["box"], 0) for mark in chart["marks"])]
    assert all(_contrast(_hex(label["fill"]), background) >= 4.5 for label in outside)


def test_radar_polygon_is_zero_based_and_axis_labels_do_not_collide(observed):
    chart, painted = _chart(observed, "radar")
    lines = [mark for mark in chart["marks"] if mark["points"] and len(mark["points"]) >= len(SCORES)]
    assert len(lines) == 1, "One closed radar polygon"
    cx, cy = chart["center"]
    distances = [math.dist(point, (cx, cy)) for point in lines[0]["points"][:len(SCORES)]]
    values = [value for _, value in SCORES]
    # Radius is proportional to the score only when the radial scale starts at zero.
    ratios = [distance / max(distances) for distance in distances]
    assert ratios == pytest.approx([value / max(values) for value in values], abs=.03), ratios
    names = [text for text in _texts(chart) if text["text"] in {metric for metric, _ in SCORES}]
    assert sorted(text["text"] for text in names) == sorted(metric for metric, _ in SCORES)
    for index, text in enumerate(names):
        assert _inside(text["box"], _canvas(chart)), text["text"]
        assert all(_disjoint(text["box"], other["box"]) for other in names[index + 1:]), text["text"]


def test_scatter_markers_are_filled_and_large_enough_to_see(observed):
    chart, _ = _chart(observed, "scatter")
    points = [mark for mark in chart["marks"] if mark["datum"]]
    assert len(points) == 150
    for mark in points:
        assert mark["fill"] not in (None, "", "none", "transparent"), mark
        assert mark["fillOpacity"] in (None, "") or float(mark["fillOpacity"]) >= .6, mark
        assert min(mark["box"]["width"], mark["box"]["height"]) >= 6, mark


def test_histogram_bins_read_as_ranges_with_a_count_axis(observed):
    chart, painted = _chart(observed, "histogram")
    texts = _texts(chart, labels=False)
    assert "count" in [text["text"] for text in texts], "Histogram y axis must be titled count"
    assert "latency_ms" in [text["text"] for text in texts], "Histogram x axis must name the binned field"
    ranges = [text for text in texts if re.fullmatch(r"-?[\d,.]+\s*[–-]\s*-?[\d,.]+", text["text"])]
    assert len(ranges) >= 3, [text["text"] for text in texts]
    for index, text in enumerate(ranges):
        assert text["text"] in painted
        assert _inside(text["box"], _canvas(chart)), text["text"]
        assert all(_disjoint(text["box"], other["box"]) for other in ranges[index + 1:]), text["text"]
