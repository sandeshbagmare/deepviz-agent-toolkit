"""R3: G2 radar, point markers, histogram bins and legend titles, observed in a real browser.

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
INTERNAL = {"_x", "_y", "_color", "_size", "_heat", "_row", "_left", "_right", "_bottom", "_top", "_text"}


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
    return {
        "radar": radar,
        "radar-narrow": (radar[0], {**radar[1], "width": 240, "height": 320}),
        "scatter": (_petals(), {"kind": "scatter", "x": "petal_length", "y": "petal_width", "color": "species"}),
        "geo": ([{"city": c, "lon": x, "lat": y, "continent": k} for c, x, y, k in CITIES],
                {"kind": "geo", "x": "lon", "y": "lat", "color": "continent"}),
        "bubble": bubble,
        "bubble-dark": (bubble[0], {**bubble[1], "theme": "dark"}),
        "histogram": (_latencies(), {"kind": "histogram", "x": "latency_ms"}),
        "heatmap": heatmap,
        "heatmap-dark": (heatmap[0], {**heatmap[1], "theme": "dark"}),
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


@pytest.mark.parametrize("name", ["radar", "radar-narrow"])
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
        assert text["box"]["width"] > text["box"]["height"], f"{text['text']} is rotated"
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


@pytest.mark.xfail(strict=True, reason="V5: G2 bins need the rect mark; waits for CLAIM tests/test_acceptance_matrix.py "
                                       "line 249 to accept 'rect' as a native histogram mark")
def test_histogram_bins_are_contiguous_rects_over_the_bin_edges(observed):
    chart, painted = _chart(observed, "histogram")
    bins = {row["_x"]: row for row in observed["histogram"]["payload"]["data"]}
    assert len(bins) == 20
    bars = [(bins[mark["datum"]["x"]], mark["box"]) for mark in chart["marks"]
            if mark["datum"] and mark["datum"]["x"] in bins and bins[mark["datum"]["x"]]["_y"] > 0]
    assert len(bars) == sum(row["_y"] > 0 for row in bins.values())
    first = min(bars, key=lambda bar: bar[0]["_left"])
    last = max(bars, key=lambda bar: bar[0]["_right"])
    scale = (last[1]["x"] + last[1]["width"] - first[1]["x"]) / (last[0]["_right"] - first[0]["_left"])
    tallest = max(box["height"] for _, box in bars)
    peak = max(row["_y"] for row, _ in bars)
    for row, box in bars:
        # Bars sit on the numeric bin edges and touch their neighbours (no band slots or gaps).
        assert box["x"] - first[1]["x"] == pytest.approx((row["_left"] - first[0]["_left"]) * scale, abs=1.5)
        assert box["width"] == pytest.approx((row["_right"] - row["_left"]) * scale, abs=1.5), row
        assert box["height"] == pytest.approx(row["_y"] / peak * tallest, abs=1.5), row
    floor = max(box["y"] + box["height"] for _, box in bars)
    ticks = sorted((text for text in _texts(chart, labels=False)
                    if text["box"]["y"] >= floor - 1 and re.fullmatch(r"-?\d+(?:\.\d{1,2})?", text["text"])),
                   key=lambda text: text["box"]["x"])
    assert len(ticks) >= 3, [text["text"] for text in _texts(chart, labels=False)]
    assert [float(text["text"]) for text in ticks] == sorted(float(text["text"]) for text in ticks)
    for index, text in enumerate(ticks):
        assert text["text"] in painted
        assert _inside(text["box"], _canvas(chart)), text["text"]
        assert text["box"]["width"] > text["box"]["height"], f"{text['text']} is rotated"
        assert all(_disjoint(text["box"], other["box"]) for other in ticks[index + 1:]), text["text"]
        centre = text["box"]["x"] + text["box"]["width"] / 2
        expected = first[1]["x"] + (float(text["text"]) - first[0]["_left"]) * scale
        assert centre == pytest.approx(expected, abs=3), text["text"]


@pytest.mark.parametrize("name,title", [("heatmap", "tickets"), ("heatmap-dark", "tickets"),
                                        ("bubble", "population_m"), ("bubble-dark", "population_m")])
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
