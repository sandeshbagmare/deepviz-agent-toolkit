"""R3: G2 radar, point markers and legend titles, observed in a real browser.

The pinned G2 5.4.8 runtime is served from a local node_modules through Node Playwright, as in
test_r45_antv_subnormal_heatmap.py. The module skips only when Node, Playwright/Chromium or
@antv/g2 is absent. Fixtures are realistic: many points and real distributions.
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
SCORES = [("Speed", 82), ("Reliability", 91), ("Comfort", 64), ("Safety", 88), ("Efficiency", 73), ("Price", 55)]
COUNTRIES = [("Norway", 82, 83.2, 5.5), ("India", 2.5, 70.1, 1428), ("Brazil", 9.0, 75.9, 216),
             ("Japan", 34, 84.5, 124), ("Nigeria", 1.6, 53.9, 224), ("Germany", 52, 81.3, 84),
             ("Mexico", 11, 75.0, 128), ("Kenya", 2.1, 62.7, 55), ("Chile", 16, 80.7, 19.6),
             ("Vietnam", 4.3, 75.4, 99), ("Egypt", 3.5, 70.2, 113), ("Canada", 53, 82.3, 39)]
CITIES = [("London", -0.13, 51.51, "Europe"), ("Lagos", 3.38, 6.52, "Africa"), ("Cairo", 31.24, 30.04, "Africa"),
          ("Mumbai", 72.88, 19.08, "Asia"), ("Tokyo", 139.69, 35.69, "Asia"), ("Sydney", 151.21, -33.87, "Oceania"),
          ("New York", -74.01, 40.71, "Americas"), ("Sao Paulo", -46.63, -23.55, "Americas"),
          ("Anchorage", -149.9, 61.22, "Americas"), ("Auckland", 174.76, -36.85, "Oceania")]
BACKGROUND = {"light": "#ffffff", "dark": "#171b26"}
AREA_ROWS = [
    {"period": "third", "value": 30, "series": "B"},
    {"period": "third", "value": 3, "series": "A"},
    {"period": "first", "value": 10, "series": "B"},
    {"period": "first", "value": 1, "series": "A"},
    {"period": "second", "value": 20, "series": "B"},
    {"period": "second", "value": 2, "series": "A"},
]
INTERNAL = {"_x", "_y", "_color", "_size", "_heat", "_row", "_left", "_right", "_bottom", "_top", "_text"}


def _petals() -> list[dict]:
    rng = random.Random(3)
    rows = []
    for species, (length, width) in {"setosa": (1.5, .25), "versicolor": (4.3, 1.3), "virginica": (5.6, 2.0)}.items():
        rows += [{"petal_length": round(rng.gauss(length, .4), 2), "petal_width": round(rng.gauss(width, .2), 2),
                  "species": species} for _ in range(50)]
    return rows


def _tickets() -> list[dict]:
    rng = random.Random(4)
    rows = []
    for day_index, day in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
        for slot in range(8):
            busy = 40 + 90 * math.exp(-((slot - 4) ** 2) / 4) * (.55 if day_index >= 5 else 1)
            rows.append({"weekday": day, "hour": f"{slot * 3:02d}:00", "tickets": round(busy + rng.uniform(-8, 8))})
    return rows


def _cases() -> dict[str, tuple[list[dict], dict]]:
    radar = ([{"metric": name, "score": value} for name, value in SCORES],
             {"kind": "radar", "x": "metric", "y": "score"})
    bubble = ([{"country": c, "gdp_per_capita_k": g, "life_expectancy": e, "population_m": p}
               for c, g, e, p in COUNTRIES],
              {"kind": "bubble", "x": "gdp_per_capita_k", "y": "life_expectancy", "size": "population_m"})
    heatmap = (_tickets(), {"kind": "heatmap", "x": "hour", "y": "weekday", "color": "tickets"})
    area = (AREA_ROWS, {"kind": "area", "x": "period", "y": "value", "color": "series"})
    return {
        "radar": radar,
        "radar-narrow": (radar[0], {**radar[1], "width": 240, "height": 320}),
        "scatter": (_petals(), {"kind": "scatter", "x": "petal_length", "y": "petal_width", "color": "species"}),
        "geo": ([{"city": c, "lon": x, "lat": y, "continent": k} for c, x, y, k in CITIES],
                {"kind": "geo", "x": "lon", "y": "lat", "color": "continent"}),
        "bubble": bubble,
        "bubble-dark": (bubble[0], {**bubble[1], "theme": "dark"}),
        "heatmap": heatmap,
        "heatmap-dark": (heatmap[0], {**heatmap[1], "theme": "dark"}),
        "area": area,
        "area-dark": (area[0], {**area[1], "theme": "dark"}),
        "area-narrow": (area[0], {**area[1], "width": 240, "height": 320}),
        "area-narrow-dark": (area[0], {**area[1], "theme": "dark", "width": 240, "height": 320}),
    }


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
    pages, payloads = {}, {}
    for name, (rows, fields) in _cases().items():
        spec = {"title": "R3 " + name, "aggregation": "none", "width": 900, "height": 520, **fields}
        artifact = render(rows, spec, "antv", root / name)
        pages[name] = next(path for path in artifact.paths if path.endswith(".html"))
        manifest = next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
        payloads[name] = json.loads(manifest.read_text(encoding="utf-8"))["native_specs"][0]
    (root / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    result = root / "observed.json"
    subprocess.run(["node", str(PROBE), str(root / "pages.json"), str(tools), str(result)],
                   check=True, timeout=600)
    cases = json.loads(result.read_text(encoding="utf-8"))["cases"]
    for name, case in cases.items():
        case["payload"] = payloads[name]
    return cases


def _chart(observed, name):
    case = observed[name]
    assert case.get("ready") == "resolved" and not case.get("harnessError"), case
    assert case["errors"] == [], case["errors"]
    assert case["failedRequests"] == [], case["failedRequests"]
    assert case["requests"] == [CDN]
    return case["charts"][0], case["painted"]


def _texts(chart) -> list[dict]:
    """Visible, non-empty scene texts."""
    return [text for text in chart["texts"] if text["visible"] and text["text"].strip()]


def _inside(inner: dict, outer: dict, slack: float = 1) -> bool:
    return (inner["x"] >= outer["x"] - slack and inner["y"] >= outer["y"] - slack
            and inner["x"] + inner["width"] <= outer["x"] + outer["width"] + slack
            and inner["y"] + inner["height"] <= outer["y"] + outer["height"] + slack)


def _disjoint(a: dict, b: dict) -> bool:
    return (a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"]
            or a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"])


def _canvas(chart) -> dict:
    return {"x": 0, "y": 0, "width": chart["width"], "height": chart["height"]}


def _hex(color: str | None) -> str:
    named = {"#000": "#000000", "#fff": "#ffffff", "black": "#000000", "white": "#ffffff"}
    assert isinstance(color, str) and re.fullmatch(r"#[0-9a-f]{6}", named.get(color.lower(), color.lower())), color
    return named.get(color.lower(), color.lower())


def _contrast(foreground: str, background: str) -> float:
    def luminance(color: str) -> float:
        rgb = [int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]

    low, high = sorted([luminance(foreground), luminance(background)])
    return (high + .05) / (low + .05)


def _painted_color(text: dict, background: str) -> str:
    """The text color as it lands on the background after fill and element opacity."""
    alpha = 1.0
    for key in ("fillOpacity", "opacity"):
        if text.get(key) not in (None, ""):
            alpha *= float(text[key])
    fore, back = _hex(text["fill"]), _hex(background)
    mixed = [round(alpha * int(fore[i:i + 2], 16) + (1 - alpha) * int(back[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{value:02x}" for value in mixed)


@pytest.mark.parametrize("name", ["radar", pytest.param("radar-narrow", marks=pytest.mark.xfail(
    strict=True, reason="V4 at 240 px: G2 keeps arc-axis labels at the full radius, so the two longest labels clip"))])
def test_radar_polygon_is_zero_based_and_axis_labels_are_horizontal(observed, name):
    chart, _ = _chart(observed, name)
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
        assert text["box"]["height"] <= 18, f"{text['text']} is rotated"
        assert all(_disjoint(text["box"], other["box"]) for other in names[index + 1:]), text["text"]


@pytest.mark.parametrize("name,count", [("scatter", 150), ("geo", len(CITIES)), ("bubble", len(COUNTRIES))])
def test_point_markers_are_filled_and_large_enough_to_see(observed, name, count):
    chart, _ = _chart(observed, name)
    points = [mark for mark in chart["marks"] if mark["datum"]]
    assert len(points) == count
    for mark in points:
        assert mark["fill"] not in (None, "", "none", "transparent"), mark
        assert mark["fillOpacity"] in (None, "") or float(mark["fillOpacity"]) >= .6, mark
        assert min(mark["box"]["width"], mark["box"]["height"]) >= 8, mark
    if name == "bubble":
        assert max(mark["box"]["width"] for mark in points) <= .2 * chart["width"], "Bubble range is unbounded"


@pytest.mark.parametrize("name,title", [("bubble", "population_m"), ("bubble-dark", "population_m")])
def test_continuous_legend_is_titled_with_the_field_and_readable(observed, name, title):
    chart, painted = _chart(observed, name)
    # D-008 (CORE, Wave 2) will capitalize titles and show underscores as spaces; accept both spellings.
    legend = [text for text in _texts(chart) if text["text"].lower().replace(" ", "_") == title]
    assert len(legend) == 1 and legend[0]["text"] in painted, [text["text"] for text in _texts(chart)]
    background = BACKGROUND["dark" if "dark" in name else "light"]
    assert _contrast(_painted_color(legend[0], background), background) >= 4.5, legend[0]


def test_no_drawn_text_is_an_internal_channel_name(observed):
    for name in observed:
        chart, painted = _chart(observed, name)
        assert not INTERNAL.intersection(text["text"] for text in _texts(chart)), name
        assert not INTERNAL.intersection(painted), name


@pytest.mark.parametrize("name", ["area", "area-dark", "area-narrow", "area-narrow-dark"])
def test_grouped_area_keeps_palette_outlines_over_translucent_fills_and_legend(observed, name):
    from test_v1_r3_final_pixels import assert_outline_pixels

    chart, painted = _chart(observed, name)
    payload = observed[name]["payload"]
    expected_rows = {
        "B": [("third", 30), ("first", 10), ("second", 20)],
        "A": [("third", 3), ("first", 1), ("second", 2)],
    }
    expected_colors = {"B": "#386cb0", "A": "#b85c00"}
    assert [(row["_x"], row["_y"], row["_color"]) for row in payload["data"]] == [
        (row["period"], row["value"], row["series"]) for row in AREA_ROWS
    ]
    assert payload["scale"]["color"]["domain"] == list(expected_rows)
    assert len(payload["children"]) == 2 * len(expected_rows)
    for kind in ("area", "line"):
        marks = [mark for mark in payload["children"] if mark["type"] == kind]
        assert len(marks) == len(expected_rows)
        for mark, (series, rows) in zip(marks, expected_rows.items(), strict=True):
            assert [(row["_x"], row["_y"], row["_color"]) for row in mark["data"]] == [
                (period, value, series) for period, value in rows]
            assert not mark.get("transform"), mark

    fills = [mark for mark in chart["marks"] if mark.get("fill") and mark.get("fillOpacity") not in (None, "")]
    outlines = [mark for mark in chart["marks"] if mark.get("stroke") and float(mark.get("lineWidth") or 0) >= 2]
    expected = {"#386cb0", "#b85c00"}
    assert expected <= {_hex(mark["fill"]) for mark in fills}, fills
    assert expected <= {_hex(mark["stroke"]) for mark in outlines}, outlines
    assert all(.15 <= float(mark["fillOpacity"]) <= .35 for mark in fills), fills
    assert all(mark.get("lineDash") in (None, "", [], "[]") for mark in outlines), outlines
    assert all(series in painted for series in ("B", "A")), painted
    labels = [text["text"] for text in _texts(chart)]
    assert labels.count("B") == labels.count("A") == 1, labels
    legend_colors = {
        item["label"]: _hex(item["marker"]["fill"])
        for item in chart["legend"]
        if item.get("marker") and item["marker"].get("fill")
    }
    assert legend_colors == expected_colors, chart["legend"]
    for mark in fills:
        assert mark["series"] in legend_colors, mark
        assert _hex(mark["fill"]) == legend_colors[mark["series"]], mark
    for mark in outlines:
        assert mark["series"] in legend_colors, mark
        assert _hex(mark["stroke"]) == legend_colors[mark["series"]], mark
    assert_outline_pixels(observed[name]["screenshot"], outlines)
