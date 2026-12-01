"""Vega-Lite acceptance checks through the public renderer and real vl-convert."""
from __future__ import annotations

import importlib
import importlib.util
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest
import vl_convert as vlc
from deepviz.models import Artifact
from matplotlib.colors import to_rgb


def _render(data: Any, spec: dict[str, Any], tmp_path: Path) -> tuple[Artifact, dict, ET.Element]:
    assert importlib.util.find_spec("deepviz.render"), "The public deepviz.render module is missing"
    render = importlib.import_module("deepviz.render").render
    artifact = render(data, spec, engine="vega", output_dir=tmp_path)
    assert isinstance(artifact, Artifact)
    assert artifact.engine == "vega"
    assert artifact.mime_type == "image/svg+xml"
    paths = [Path(path) for path in artifact.paths]
    assert paths and all(path.is_file() and path.is_relative_to(tmp_path) for path in paths)
    svg_paths = [path for path in paths if path.suffix == ".svg"]
    assert len(svg_paths) == 1
    root = ET.fromstring(svg_paths[0].read_text(encoding="utf-8"))
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    manifest_path, = [path for path in paths if path.name == "manifest.json"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["engine"] == "vega"
    assert manifest["warnings"] == artifact.warnings
    for native in manifest["native_specs"]:
        compiled = vlc.vegalite_to_vega(native)
        assert compiled["$schema"].startswith("https://vega.github.io/schema/vega/")
        ET.fromstring(vlc.vega_to_svg(compiled))
    return artifact, manifest, root


def _values(native: dict, channel: str) -> list[Any]:
    field = native["encoding"][channel]["field"]
    return [row[field] for row in native["data"]["values"]]


def _channel_title(native: dict, channel: str) -> str:
    encoding = native["encoding"][channel]
    return encoding.get("title", encoding["field"])


def _labels(root: ET.Element, role: str) -> list[dict[str, str]]:
    return [dict(part.split(": ", 1) for part in element.attrib["aria-label"].split("; "))
            for element in root.iter() if element.get("aria-roledescription") in {role, role + " mark"}
            and "aria-label" in element.attrib]


def _number(value: str) -> float:
    # Vega uses the typographic minus in visible/accessible formatted numbers.
    return float(value.replace("\N{MINUS SIGN}", "-"))


def _text(root: ET.Element) -> set[str]:
    return {"".join(element.itertext()) for element in root.iter()
            if element.tag == "{http://www.w3.org/2000/svg}text"}


def _scene_marks(node: Any, marktype: str) -> list[dict]:
    if isinstance(node, dict):
        if node.get("marktype") == marktype and node.get("role") == "mark":
            return [node]
        return [mark for value in node.values() for mark in _scene_marks(value, marktype)]
    if isinstance(node, list):
        return [mark for value in node for mark in _scene_marks(value, marktype)]
    return []


def _luminance(color: str) -> float:
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
              for value in to_rgb(color)]
    return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear, strict=True))


def test_categorical_bars_keep_exact_labels_signed_values_and_zero(tmp_path):
    rows = [{"code": "001", "margin": -7.25}, {"code": "1e3", "margin": 0},
            {"code": "FY24 & East", "margin": 14.5}]
    artifact, manifest, svg = _render(rows, {"kind": "bar", "x": "code", "y": "margin"}, tmp_path)
    native = manifest["native_specs"][0]
    assert native["encoding"]["x"]["type"] == "nominal"
    assert native["encoding"]["y"]["type"] == "quantitative"
    assert _values(native, "x") == ["001", "1e3", "FY24 & East"]
    assert _values(native, "y") == [-7.25, 0, 14.5]
    assert {"001", "1e3", "FY24 & East"} <= _text(svg)
    labels = _labels(svg, "bar")
    assert [(row["code"], _number(row["margin"])) for row in labels] == [
        ("001", -7.25), ("1e3", 0), ("FY24 & East", 14.5),
    ]
    assert (artifact.input_count, artifact.output_count) == (3, 3)
    assert not artifact.warnings


def test_iso_date_line_uses_temporal_spacing_instead_of_category_slots(tmp_path):
    rows = [{"day": "2026-01-31", "sales": 31}, {"day": "2026-01-01", "sales": 1},
            {"day": "2026-01-02", "sales": 2}]
    _, manifest, svg = _render(rows, {"kind": "line", "x": "day", "y": "sales"}, tmp_path)
    native = manifest["native_specs"][0]
    assert native["encoding"]["x"]["type"] == "temporal"
    assert native["encoding"]["y"]["type"] == "quantitative"
    assert _values(native, "x") == ["2026-01-31", "2026-01-01", "2026-01-02"]
    scene = vlc.vegalite_to_scenegraph(native)
    line, = _scene_marks(scene, "line")
    points = line["items"]
    assert len(points) == 3
    positions = [point["x"] for point in points]
    assert positions == sorted(positions)
    assert (positions[2] - positions[1]) / (positions[1] - positions[0]) == pytest.approx(29)
    assert any("time scale" in element.get("aria-label", "").lower()
               or "utc scale" in element.get("aria-label", "").lower() for element in svg.iter())


def test_bubble_coordinates_size_and_series_have_distinct_correct_types(tmp_path):
    rows = [{"distance": 2, "cost": 17, "population": 4, "region": "North"},
            {"distance": 10, "cost": 3, "population": 36, "region": "South"}]
    _, manifest, svg = _render(rows, {"kind": "bubble", "x": "distance", "y": "cost",
                                    "size": "population", "color": "region"}, tmp_path)
    native = manifest["native_specs"][0]
    assert {name: native["encoding"][name]["type"] for name in ("x", "y", "size", "color")} == {
        "x": "quantitative", "y": "quantitative", "size": "quantitative", "color": "nominal",
    }
    assert _values(native, "x") == [2, 10]
    assert _values(native, "y") == [17, 3]
    assert _values(native, "size") == [4, 36]
    assert _values(native, "color") == ["North", "South"]
    labels = _labels(svg, "point")
    # Internal underscore-prefixed size fields can be omitted from generated
    # ARIA descriptions; the native values and actual symbol areas must still
    # be exact. Do not invent an ARIA key that vl-convert never exports.
    assert {(_number(row["distance"]), _number(row["cost"]), row["region"]) for row in labels} == {
        (2, 17, "North"), (10, 3, "South"),
    }
    symbols = _scene_marks(vlc.vegalite_to_scenegraph(native), "symbol")
    points = [point for symbol in symbols for point in symbol["items"]]
    sizes = {dict(part.split(": ", 1) for part in point["description"].split("; "))["region"]: point["size"]
             for point in points}
    assert set(sizes) == {"North", "South"}
    reference = {
        "data": {"values": rows}, "mark": "point", "width": native["width"], "height": native["height"],
        "encoding": {"x": {"field": "distance", "type": "quantitative"},
                     "y": {"field": "cost", "type": "quantitative"},
                     "size": {"field": "population", "type": "quantitative"},
                     "color": {"field": "region", "type": "nominal"}},
    }
    reference_points = [point for mark in _scene_marks(vlc.vegalite_to_scenegraph(reference), "symbol")
                        for point in mark["items"]]
    reference_sizes = {
        dict(part.split(": ", 1) for part in point["description"].split("; "))["region"]: point["size"]
        for point in reference_points
    }
    # Vega uses a nonzero minimum symbol area, so an area ratio of exactly9 is
    # not its default scale. Compare to original-field compiled geometry.
    assert sizes == pytest.approx(reference_sizes)
    assert 0 < sizes["North"] < sizes["South"]


def test_heatmap_colors_encode_measure_not_row_count_or_category_number(tmp_path):
    rows = [{"day": "Mon", "team": "West", "revenue": 3.5},
            {"day": "Tue", "team": "West", "revenue": 19},
            {"day": "Mon", "team": "East", "revenue": 41}]
    _, manifest, svg = _render(rows, {"kind": "heatmap", "x": "day", "y": "team",
                                    "color": "revenue"}, tmp_path)
    native = manifest["native_specs"][0]
    assert [native["encoding"][name]["type"] for name in ("x", "y", "color")] == [
        "nominal", "nominal", "quantitative",
    ]
    assert _values(native, "y") == ["West", "West", "East"]
    assert _values(native, "color") == [3.5, 19, 41]
    labels = _labels(svg, "rect")
    assert {(row["day"], row["team"]) for row in labels} == {("Mon", "West"), ("Tue", "West"), ("Mon", "East")}
    # The hidden _heat field need not appear in ARIA. Compare the *rendered*
    # fills to an independent original-field Vega-Lite reference, in addition
    # to the exact native measure assertion above.
    reference = {
        "data": {"values": rows}, "mark": "rect",
        "encoding": {"x": {"field": "day", "type": "nominal"},
                     "y": {"field": "team", "type": "nominal"},
                     "color": {"field": "revenue", "type": "quantitative"}},
    }
    actual_cells = [point for mark in _scene_marks(vlc.vegalite_to_scenegraph(native), "rect")
                    for point in mark["items"]]
    reference_cells = [point for mark in _scene_marks(vlc.vegalite_to_scenegraph(reference), "rect")
                       for point in mark["items"]]
    assert [point["fill"] for point in actual_cells] == [point["fill"] for point in reference_cells]
    assert len({point["fill"] for point in actual_cells}) == 3
    assert {"Mon", "Tue", "West", "East"} <= _text(svg)


def test_boxplot_renders_group_quartiles_medians_and_outlier_without_aggregation(tmp_path):
    rows = [{"cohort": group, "score": value} for group, values in [
        ("Control", [0, 2, 4, 6, 100]), ("Treated", [10, 12, 14, 16, 18]),
    ] for value in values]
    artifact, manifest, svg = _render(rows, {"kind": "box", "x": "cohort", "y": "score",
                                           "aggregation": "none"}, tmp_path)
    native = manifest["native_specs"][0]
    assert _values(native, "y") == [0, 2, 4, 6, 100, 10, 12, 14, 16, 18]
    boxes = _labels(svg, "box")
    assert len(boxes) == 2
    statistics = {row["cohort"]: tuple(float(next(value for key, value in row.items()
                                                if key.startswith(prefix)))
                                      for prefix in ("Min of ", "Q1 of ", "Median of ", "Q3 of ", "Max of "))
                  for row in boxes}
    assert statistics == {"Control": (0, 2, 4, 6, 100), "Treated": (10, 12, 14, 16, 18)}
    assert any(row["cohort"] == "Control" and float(row["score"]) == 100
               for row in _labels(svg, "point"))
    assert artifact.output_count == 10
    assert manifest["charts"][0]["rendered_kind"] == "box"


def test_violin_estimates_separate_densities_with_modes_at_each_group_center(tmp_path):
    rows = [{"cohort": group, "score": value} for group, values in [
        ("Control", [0, 1, 2, 3, 4]), ("Treated", [20, 21, 22, 23, 24]),
    ] for value in values]
    artifact, manifest, svg = _render(rows, {"kind": "violin", "x": "cohort", "y": "score",
                                           "aggregation": "none"}, tmp_path)
    native = manifest["native_specs"][0]
    assert manifest["charts"][0]["rendered_kind"] == "violin"
    assert not any("fallback" in warning.lower() for warning in artifact.warnings)
    assert len(native["data"]["values"]) == 10
    density, = [transform for transform in native["transform"] if "density" in transform]
    assert density.get("groupby"), "One global KDE is not a grouped violin plot"
    assert sorted({row[density["groupby"][0]] for row in native["data"]["values"]}) == [
        "Control", "Treated",
    ]
    areas = _scene_marks(vlc.vegalite_to_scenegraph(native), "area")
    assert len(areas) == 2
    modes = []
    for area in areas:
        samples = [dict(part.split(": ", 1) for part in item["description"].split("; "))
                   for item in area["items"]]
        assert len(samples) >= 20
        pairs = [(float(sample[_channel_title(native, "x")]), float(sample[_channel_title(native, "y")]))
                 for sample in samples]
        assert all(math.isfinite(density_value) and density_value >= 0 for density_value, _ in pairs)
        modes.append(max(pairs)[1])
    assert sorted(modes) == pytest.approx([2, 22], abs=0.3)
    assert {"Control", "Treated"} <= _text(svg)
    assert len(_labels(svg, "area mark")) == 2


def test_dark_theme_reaches_svg_background_axes_title_and_legend(tmp_path):
    _, manifest, svg = _render([{"label": "North", "value": 12, "region": "East"}], {
        "kind": "bar", "x": "label", "y": "value", "color": "region",
        "theme": "dark", "title": "Readable dark chart",
    }, tmp_path)
    native = manifest["native_specs"][0]
    background = native["background"]
    assert _luminance(background) < 0.05
    background_rects = [element for element in svg
                        if element.tag.endswith("}rect") and element.get("fill") == background]
    assert background_rects, "The exported SVG, not just the manifest, needs the dark background"
    labels = [element for element in svg.iter() if element.tag.endswith("}text") and element.text]
    assert {"North", "East", "Readable dark chart"} <= _text(svg)
    assert labels
    assert all((_luminance(element.attrib["fill"]) + 0.05) / (_luminance(background) + 0.05) >= 4.5
               for element in labels)


def test_exported_svg_uses_requested_outer_dimensions(tmp_path):
    _, _, svg = _render([{"label": "A", "value": 3}], {
        "kind": "bar", "x": "label", "y": "value", "width": 720, "height": 420,
    }, tmp_path)
    assert float(svg.attrib["width"].removesuffix("px")) == pytest.approx(720)
    assert float(svg.attrib["height"].removesuffix("px")) == pytest.approx(420)
    # An SVG viewBox is a user-coordinate system, not its physical viewport.
    # PreserveAspectRatio may legitimately letterbox; the actual rasterized
    # exported SVG must nevertheless have the requested pixel dimensions.
    viewbox = [float(value) for value in svg.attrib["viewBox"].split()]
    assert len(viewbox) == 4 and viewbox[2] > 0 and viewbox[3] > 0
    from io import BytesIO

    from PIL import Image

    with Image.open(BytesIO(vlc.svg_to_png(ET.tostring(svg, encoding="unicode")))) as image:
        assert image.size == (720, 420)


def test_untrusted_title_field_and_category_are_inert_svg_text(tmp_path):
    attack = '</script><script>alert("vega")</script>&'
    field = "label </script><script>alert(1)</script>"
    _, manifest, svg = _render([{field: attack, "amount": 17}], {
        "kind": "bar", "x": field, "y": "amount", "title": attack, "description": attack,
    }, tmp_path)
    native = manifest["native_specs"][0]
    assert native["title"] == attack
    assert _values(native, "x") == [attack]
    bar, = _labels(svg, "bar")
    assert bar[field] == attack
    assert float(bar["amount"]) == 17
    for element in svg.iter():
        assert element.tag.rsplit("}", 1)[-1].lower() not in {
            "script", "image", "foreignobject", "iframe", "object", "embed",
        }
        assert not any(key.rsplit("}", 1)[-1].lower().startswith("on") for key in element.attrib)
        assert not any(value.lstrip().lower().startswith("javascript:") for value in element.attrib.values())


def test_radar_fallback_is_named_in_artifact_and_manifest_warnings(tmp_path):
    rows = [{"metric": "Latency", "score": 37}, {"metric": "Throughput", "score": 84},
            {"metric": "Reliability", "score": 61}]
    artifact, manifest, svg = _render(rows, {
        "kind": "radar", "x": "metric", "y": "score",
    }, tmp_path)
    chart, = manifest["charts"]
    assert chart["requested_kind"] == "radar"
    assert chart["rendered_kind"] == "line"
    assert any(all(word in warning.lower() for word in ("fallback", "radar", "line"))
               for warning in artifact.warnings)
    assert _values(manifest["native_specs"][0], "y") == [37, 84, 61]
    assert {"Latency", "Throughput", "Reliability"} <= _text(svg)
    line, = _scene_marks(vlc.vegalite_to_scenegraph(manifest["native_specs"][0]), "line")
    assert len(line["items"]) == 3


def test_dashboard_normalizes_each_child_data_path_and_mapping_independently(tmp_path):
    data = {"revenue": {"rows": [{"product": "Widget", "usd": 7}, {"product": "Gadget", "usd": 19}]},
            "quality": {"rows": [{"team": "North", "rate": 0.91}, {"team": "South", "rate": 0.82},
                                 {"team": "West", "rate": 0.76}]}}
    artifact, manifest, svg = _render(data, {"kind": "dashboard", "title": "Independent sources", "charts": [
        {"kind": "bar", "title": "Revenue", "x": "product", "y": "usd", "data_path": "revenue.rows"},
        {"kind": "bar", "title": "Quality", "x": "team", "y": "rate", "data_path": "quality.rows"},
    ]}, tmp_path)
    revenue, quality = manifest["native_specs"]
    assert _values(revenue, "x") == ["Widget", "Gadget"]
    assert _values(revenue, "y") == [7, 19]
    assert _values(quality, "x") == ["North", "South", "West"]
    assert _values(quality, "y") == [0.91, 0.82, 0.76]
    assert (artifact.input_count, artifact.output_count) == (3, 5)
    labels = _labels(svg, "bar")
    assert {(row["product"], float(row["usd"])) for row in labels if "product" in row} == {
        ("Widget", 7), ("Gadget", 19),
    }
    assert {(row["team"], float(row["rate"])) for row in labels if "team" in row} == {
        ("North", 0.91), ("South", 0.82), ("West", 0.76),
    }


def test_dashboard_native_children_recompile_and_preserve_independent_mapped_values(tmp_path):
    _, manifest, svg = _render({"first": [{"category": "A", "amount": 8}],
                              "second": [{"category": "B", "other": 13}]}, {
        "kind": "dashboard", "title": "Composition", "charts": [
            {"kind": "bar", "title": "First panel", "x": "category", "y": "amount",
             "theme": "dark", "data_path": "first"},
            {"kind": "bar", "title": "Second panel", "x": "category", "y": "other", "data_path": "second"},
        ],
    }, tmp_path)
    children = manifest["native_specs"]
    assert len(children) == 2
    assert [(_values(child, "x"), _values(child, "y")) for child in children] == [
        (["A"], [8]), (["B"], [13]),
    ]
    for child, expected_title in zip(children, ("First panel", "Second panel"), strict=True):
        # $schema/config are optional properties, not proof of standalone
        # rendering. Actually compile the original child and check its title
        # and independent values. Theme honoring has a separate visual test.
        assert "$schema" not in child or child["$schema"].startswith("https://vega.github.io/schema/vega-lite/")
        standalone = ET.fromstring(vlc.vegalite_to_svg(child))
        assert expected_title in _text(standalone)
        assert len(_labels(standalone, "bar")) == 1
    assert {"First panel", "Second panel", "Composition"} <= _text(svg)


_KIND_ROWS = [{"cat": "A&B", "val": 3, "grp": "g1", "size": 4, "lon": 10, "lat": 20, "day": "2026-01-01"},
              {"cat": "<C>", "val": 7, "grp": "g2", "size": 9, "lon": -30, "lat": 5, "day": "2026-01-05"},
              {"cat": "A&B", "val": 5, "grp": "g2", "size": 2, "lon": 40, "lat": -10, "day": "2026-01-02"}]
_KIND_SPECS = {
    "bar": {"x": "cat", "y": "val"}, "line": {"x": "day", "y": "val", "color": "grp"},
    "area": {"x": "day", "y": "val", "color": "grp"}, "scatter": {"x": "lon", "y": "val"},
    "bubble": {"x": "lon", "y": "val", "size": "size"}, "pie": {"x": "cat", "y": "val"},
    "heatmap": {"x": "cat", "y": "grp", "color": "val"}, "histogram": {"x": "val"},
    "box": {"x": "cat", "y": "val", "aggregation": "none"},
    "violin": {"x": "cat", "y": "val", "aggregation": "none"}, "radar": {"x": "cat", "y": "val"},
    "treemap": {"x": "cat", "y": "val"}, "sunburst": {"x": "cat", "y": "val"},
    "funnel": {"x": "cat", "y": "val"}, "gauge": {"x": "cat", "y": "val"},
    "geo": {"x": "lon", "y": "lat"}, "table": {},
}


@pytest.mark.parametrize("kind", sorted(_KIND_SPECS))
def test_every_kind_draws_literal_title_and_user_facing_axis_legend_titles(tmp_path, kind):
    title = 'Q3 <b>&"x\' report'
    _, _, svg = _render(_KIND_ROWS, {"kind": kind, "title": title, **_KIND_SPECS[kind]}, tmp_path)
    texts = _text(svg)
    assert title in texts
    # Internal channel fields (_x, _heat, _left, ...) must never be drawn as axis/legend titles.
    assert not [text for text in texts if text.startswith("_")]
    if kind != "table":
        assert {"cat", "lon", "val", "day"} & texts


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_composed_dashboard_parent_and_mixed_child_titles_are_visible_text(tmp_path, theme):
    parent = "Parent <&> overview"
    children = ["Bar & co", "Pie <slice>", "Violin \"dist\"", "Table 'rows'"]
    _, manifest, svg = _render(_KIND_ROWS, {"kind": "dashboard", "title": parent, "theme": theme,
                                            "columns": 2, "charts": [
        {"kind": "bar", "title": children[0], "x": "cat", "y": "val"},
        {"kind": "pie", "title": children[1], "x": "cat", "y": "val"},
        {"kind": "violin", "title": children[2], "x": "cat", "y": "val", "aggregation": "none"},
        {"kind": "table", "title": children[3]},
    ]}, tmp_path)
    titles = [element for element in svg.iter() if element.get("aria-roledescription") == "title"]
    drawn = {"".join(element.itertext()) for title in titles for element in title.iter()
             if element.tag == "{http://www.w3.org/2000/svg}text"}
    assert {parent, *children} <= drawn
    for title in titles:
        for element in title.iter():
            assert element.get("display") != "none" and element.get("opacity") not in {"0", "0.0"}
    assert [child["title"] for child in manifest["native_specs"]] == children


def test_numeric_bar_categories_get_full_width_discrete_bars(tmp_path):
    rows = [{"year": 2020, "sales": 4}, {"year": 2021, "sales": 9}, {"year": 2024, "sales": 6}]
    _, manifest, _ = _render(rows, {"kind": "bar", "x": "year", "y": "sales"}, tmp_path)
    native = manifest["native_specs"][0]
    assert native["encoding"]["x"]["type"] == "ordinal"
    assert _values(native, "x") == [2020, 2021, 2024]
    bars = [item for mark in _scene_marks(vlc.vegalite_to_scenegraph(native), "rect") for item in mark["items"]]
    assert len(bars) == 3
    assert min(bar["width"] for bar in bars) > native["width"] / 6


def test_gauge_fallback_draws_first_value_on_fixed_clamped_scale(tmp_path):
    rows = [{"metric": "CPU", "pct": 140}, {"metric": "RAM", "pct": 30}]
    artifact, manifest, _ = _render(rows, {"kind": "gauge", "x": "metric", "y": "pct"}, tmp_path)
    native = manifest["native_specs"][0]
    assert any("0" in warning and "100" in warning for warning in artifact.warnings)
    assert _values(native, "y") == [100]
    assert native["encoding"]["y"]["scale"]["domain"] == [0, 100]
    bar, = [item for mark in _scene_marks(vlc.vegalite_to_scenegraph(native), "rect") for item in mark["items"]]
    assert bar["height"] == pytest.approx(native["height"])


def test_multiline_title_draws_each_line(tmp_path):
    _, manifest, svg = _render([{"a": "x", "b": 1}], {"kind": "bar", "x": "a", "y": "b",
                                                      "title": "First line\nSecond <line>"}, tmp_path)
    assert manifest["native_specs"][0]["title"] == ["First line", "Second <line>"]
    title, = [element for element in svg.iter() if element.get("aria-roledescription") == "title"]
    lines = [element.text for element in title.iter() if element.tag.endswith("}tspan")] or [
        "".join(element.itertext()) for element in title.iter() if element.tag.endswith("}text")]
    assert lines == ["First line", "Second <line>"]


def test_violin_facets_fit_requested_width(tmp_path):
    rows = [{"g": f"G{i}", "v": value} for i in range(6) for value in (1, 2, 3, i + 4)]
    _, manifest, _ = _render(rows, {"kind": "violin", "x": "g", "y": "v", "aggregation": "none",
                                    "width": 700}, tmp_path)
    native = manifest["native_specs"][0]
    assert native["width"] * 6 <= 700
    areas = _scene_marks(vlc.vegalite_to_scenegraph(native), "area")
    assert len(areas) == 6


def test_categorical_x_keeps_source_order_issue_76(tmp_path: Path) -> None:
    data = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}, {"month": "Dec", "revenue": 5}]
    artifact, manifest, _ = _render(data, {"kind": "bar", "x": "month", "y": "revenue"}, tmp_path)
    assert manifest["native_specs"][0]["encoding"]["x"]["sort"] is None
    svg = next(Path(p) for p in artifact.paths if str(p).endswith(".svg")).read_text(encoding="utf-8")
    assert "discrete scale with 3 values: Jan, Feb, Dec" in svg
