"""R1 Wave 1 findings for the Vega-Lite engine (IDs from the R1 Wave 1 journal).

Each test names one finding and asserts the behavior the release rubric asks for, through
the public renderer and real vl-convert. They fail on 76fda119 until the matching fix lands.
"""
from __future__ import annotations

import json
import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import vl_convert as vlc
from deepviz.render import render
from matplotlib.colors import to_rgb

SVG = "{http://www.w3.org/2000/svg}"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_rng = random.Random(3)
ORDERS = [{"month": month, "region": region, "revenue": round(1000 + 4000 * _rng.random(), 2)}
          for month in MONTHS for region in ("North", "South", "East", "West") for _ in range(3)]
SERVICES = [{"service": name, "latency_ms": round(_rng.lognormvariate(math.log(mu), .4), 1)}
            for name, mu in (("auth", 80), ("search", 140), ("checkout", 220), ("profile", 95)) for _ in range(60)]
PEOPLE = [{"height_cm": round(height, 1), "cohort": cohort,
           "weight_kg": round(62 + .9 * (height - 165) + _rng.gauss(0, 6), 1)}
          for cohort, mean in (("Cohort A", 165), ("Cohort B", 178))
          for height in [_rng.gauss(mean, 7) for _ in range(60)]]
TRAFFIC = [{"date": f"2026-01-{day:02d}", "channel": channel, "visits": round(scale * (1 + .25 * math.sin(day)))}
           for day in range(1, 31) for channel, scale in (("Web", 4200), ("App", 2600))]
BROWSERS = [{"browser": name, "share": share} for name, share in [
    ("Chrome", 64.2), ("Safari", 18.6), ("Edge", 5.3), ("Firefox", 3.1), ("Samsung", 2.4), ("Other", 6.4)]]
ENERGY = [{"source": name, "twh": value} for name, value in [
    ("Coal", 10430), ("Gas", 6630), ("Hydro", 4210), ("Nuclear", 2690), ("Wind", 2330), ("Solar", 1630)]]
BUDGET = [{"department": name, "budget": value} for name, value in [
    ("Engineering", 4_200_000), ("Sales", 2_600_000), ("Marketing", 1_500_000), ("Support", 900_000),
    ("Finance", 650_000), ("HR", 480_000), ("Legal", 320_000), ("Facilities", 260_000)]]
FUNNEL = [{"stage": name, "users": value} for name, value in [
    ("Visited", 12000), ("Signed up", 5200), ("Activated", 2600), ("Subscribed", 900), ("Renewed", 420)]]
OFFICES = [{"city": name, "lon": lon, "lat": lat, "region": region} for name, lon, lat, region in [
    ("Tokyo", 139.69, 35.69, "Asia"), ("London", -0.13, 51.51, "Europe"), ("Lagos", 3.38, 6.52, "Africa"),
    ("New York", -74.01, 40.71, "Americas"), ("Sydney", 151.21, -33.87, "Oceania")]]


def _render(rows, tmp_path, **spec):
    artifact = render(rows, spec, engine="vega", output_dir=tmp_path)
    paths = [Path(path) for path in artifact.paths]
    svg = ET.fromstring(next(path for path in paths if path.suffix == ".svg").read_text(encoding="utf-8"))
    manifest = json.loads(next(path for path in paths if path.name == "manifest.json").read_text(encoding="utf-8"))
    return artifact, manifest["native_specs"][0], svg


def _texts(svg) -> list[tuple[str, ET.Element]]:
    return [("".join(element.itertext()), element) for element in svg.iter() if element.tag == SVG + "text"]


def _scene(native: dict, marktype: str) -> list[dict]:
    def walk(node):
        if isinstance(node, dict):
            if node.get("marktype") == marktype and node.get("role") == "mark":
                return [node]
            return [mark for value in node.values() for mark in walk(value)]
        if isinstance(node, list):
            return [mark for value in node for mark in walk(value)]
        return []

    return [item for mark in walk(vlc.vegalite_to_scenegraph(native)) for item in mark.get("items", [])]


def _luminance(color) -> float:
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in to_rgb(color)]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first, second) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("value", [72, 140, -12])
def test_r1_34_gauge_fallback_draws_the_true_value(tmp_path, value):
    _, _, svg = _render([{"metric": "CPU", "utilization": value}], tmp_path, kind="gauge", x="metric",
                        y="utilization", title="CPU utilization")
    tokens = {token for text, _ in _texts(svg)
              for token in text.replace("\N{MINUS SIGN}", "-").replace(",", "").split()}
    assert f"{value:g}" in tokens


@pytest.mark.parametrize("kind,rows,x,y", [
    ("pie", BROWSERS, "browser", "share"),
    ("sunburst", ENERGY, "source", "twh"),
    ("treemap", BUDGET, "department", "budget"),
])
def test_r1_27_r1_33_part_to_whole_marks_carry_labels(tmp_path, kind, rows, x, y):
    _, native, _ = _render(rows, tmp_path, kind=kind, x=x, y=y)
    drawn = " ".join(str(item.get("text", "")) for item in _scene(native, "text"))
    total = sum(row[y] for row in rows)
    missing = [row[x] for row in rows if row[y] / total >= .05
               and row[x] not in drawn and f"{100 * row[y] / total:.0f}%" not in drawn]
    assert missing == []


def test_r1_32_dark_violin_facet_headers_are_readable(tmp_path):
    _, native, svg = _render(SERVICES, tmp_path, kind="violin", x="service", y="latency_ms",
                             aggregation="none", theme="dark")
    weak = [text for text, element in _texts(svg)
            if text.strip() and _contrast(element.get("fill", "#000000"), native["background"]) < 4.5]
    assert weak == []


def test_r1_23_colored_line_has_a_single_series_legend(tmp_path):
    _, _, svg = _render(TRAFFIC, tmp_path, kind="line", x="date", y="visits", color="channel")
    legends = [element for element in svg.iter() if element.get("aria-roledescription") == "legend"]
    assert len(legends) == 1


def test_r1_22_grouped_bars_dodge_in_legend_order(tmp_path):
    _, native, _ = _render(ORDERS, tmp_path, kind="bar", x="month", y="revenue", color="region",
                           aggregation="sum")
    january = []
    for item in _scene(native, "rect"):
        fields = dict(part.split(": ", 1) for part in item.get("description", "").split("; ") if ": " in part)
        if fields.get("month") == "Jan":
            january.append((item["x"], fields["region"]))
    assert [region for _, region in sorted(january)] == ["North", "South", "East", "West"]


def test_r1_29_box_categories_keep_source_order(tmp_path):
    _, _, svg = _render(SERVICES, tmp_path, kind="box", x="service", y="latency_ms", aggregation="none")
    assert "discrete scale with 4 values: auth, search, checkout, profile" in ET.tostring(svg, encoding="unicode")


def test_r1_25_scatter_scales_fit_the_data_instead_of_starting_at_zero(tmp_path):
    _, native, _ = _render(PEOPLE, tmp_path, kind="scatter", x="height_cm", y="weight_kg", color="cohort")
    xs = [item["x"] for item in _scene(native, "symbol")]
    assert xs and min(xs) < 0.15 * native["width"], (min(xs), native["width"])


def test_r1_35_geo_axes_are_titled_longitude_and_latitude(tmp_path):
    _, _, svg = _render(OFFICES, tmp_path, kind="geo", x="lon", y="lat", color="region")
    assert {"Longitude", "Latitude"} <= {text for text, _ in _texts(svg)}


def test_r1_16_funnel_stages_show_their_values(tmp_path):
    _, native, _ = _render(FUNNEL, tmp_path, kind="funnel", x="stage", y="users")
    drawn = " ".join(str(item.get("text", "")) for item in _scene(native, "text"))
    assert [v for v in (12000, 5200, 2600, 900, 420) if f"{v:,}" not in drawn and str(v) not in drawn] == []


def test_v2_count_bar_y_axis_names_the_count(tmp_path):
    _, _, svg = _render(ORDERS, tmp_path, kind="bar", x="region", aggregation="count")
    assert any("count" in text.lower() for text, _ in _texts(svg))


@pytest.mark.parametrize("kind,settings,width,height", [
    ("bar", {"x": "month", "y": "revenue", "color": "region", "aggregation": "sum"}, 900, 520),
    ("violin", {"x": "service", "y": "latency_ms", "aggregation": "none"}, 240, 300),
])
def test_r1_37_svg_content_is_laid_out_at_the_requested_size(tmp_path, kind, settings, width, height):
    rows = ORDERS if kind == "bar" else SERVICES
    _, _, svg = _render(rows, tmp_path, kind=kind, width=width, height=height, **settings)
    view = [float(value) for value in svg.get("viewBox").split()]
    assert view[2:] == pytest.approx([width, height], abs=2)
