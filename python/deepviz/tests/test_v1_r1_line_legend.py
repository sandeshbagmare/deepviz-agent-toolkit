"""Public SVG regressions for one faithful Vega line-series legend (#175)."""

from __future__ import annotations

import copy
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from deepviz import render

SINGLE = [{"label": "Alpha", "other": 7, "series": "Replay"}]
MULTI = [
    {"label": "T2", "other": 7, "series": "Zeta"},
    {"label": "T2", "other": 3, "series": "Alpha"},
    {"label": "T2", "other": 5, "series": "Mu"},
    {"label": "T1", "other": 9, "series": "Zeta"},
    {"label": "T1", "other": 4, "series": "Alpha"},
    {"label": "T1", "other": 2, "series": "Mu"},
]
# Existing first-seen palette and alphabetical dash assignments, checked before the fix.
MULTI_STYLES = [("Zeta", "#386cb0", [2, 2]), ("Alpha", "#b85c00", []), ("Mu", "#2a9d73", [6, 3])]
SINGLE_STYLES: list[tuple[str, str, list[int]]] = [("Replay", "#386cb0", [])]
SVG = "{http://www.w3.org/2000/svg}"


def _role(root: ET.Element, role: str) -> list[ET.Element]:
    return [el for el in root.iter() if f"role-{role}" in el.get("class", "").split()]


def _dash(path: ET.Element) -> list[float]:
    return [float(part) for part in re.split(r"[, ]+", path.get("stroke-dasharray", "")) if part]


def _contrast(first: str, second: str) -> float:
    def luminance(color: str) -> float:
        rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return sum(a * b for a, b in zip(linear, [.2126, .7152, .0722], strict=True))
    values = sorted([luminance(first), luminance(second)])
    return (values[1] + .05) / (values[0] + .05)


def _assert_legend(root: ET.Element, styles: list[tuple[str, str, list[int]]], background: str) -> None:
    legends = _role(root, "legend")
    assert len(legends) == 1, f"Expected one series legend, got {len(legends)}"
    labels = [text.text for group in _role(legends[0], "legend-label") for text in group.iter(SVG + "text")]
    assert labels == [name for name, _, _ in styles]
    symbols = [path for group in _role(legends[0], "legend-symbol") for path in group.iter(SVG + "path")]
    assert len(symbols) == len(styles)
    for symbol, (_, color, dash) in zip(symbols, styles, strict=True):
        assert symbol.get("stroke") == color, "Legend stroke must match its plotted series"
        assert _dash(symbol) == dash, "Legend must retain the plotted dash distinction"
        assert "A" not in symbol.get("d", "").upper(), "A circular swatch cannot show line dashes"
        assert float(symbol.get("stroke-width", "1")) >= 1.5
        assert float(symbol.get("opacity", "1")) == float(symbol.get("stroke-opacity", "1")) == 1
        assert _contrast(color, background) >= 3


def _render(tmp_path: Path, rows: list[dict], theme: str, width: int) -> tuple[ET.Element, dict]:
    artifact = render(rows, {"kind": "line", "x": "label", "y": "other", "color": "series",
                             "aggregation": "none", "theme": theme, "width": width, "height": 520},
                      engine="vega", output_dir=tmp_path)
    folder = Path(artifact.paths[0]).parent
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert (artifact.input_count, artifact.output_count) == (len(rows), len(rows))
    assert manifest["charts"][0]["records"] == rows
    assert [(r["_x"], r["_y"], r["_color"]) for r in manifest["native_specs"][0]["data"]["values"]] == [
        (r["label"], r["other"], r["series"]) for r in rows
    ]
    return ET.parse(folder / "chart.svg").getroot(), manifest


@pytest.mark.parametrize("width", [900, 240])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("rows,styles", [(SINGLE, SINGLE_STYLES), (MULTI, MULTI_STYLES)], ids=["singleton", "multi"])
def test_public_vega_line_has_one_matching_visible_legend(tmp_path: Path, rows: list[dict],
                                                       styles: list[tuple[str, str, list[int]]],
                                                       theme: str, width: int) -> None:
    root, _ = _render(tmp_path, rows, theme, width)
    marks = _role(root, "mark")
    lines = [p for group in marks if "mark-line" in group.get("class", "").split()
             for p in group.iter(SVG + "path")]
    points = [p for group in marks if "mark-symbol" in group.get("class", "").split()
              for p in group.iter(SVG + "path")]
    assert len(lines) == len(styles)
    assert len(points) == len(rows)
    for name, color, dash in styles:
        series_lines = [p for p in lines if p.get("aria-label", "").endswith(f"series: {name}")]
        series_points = [p for p in points if p.get("aria-label", "").endswith(f"series: {name}")]
        assert len(series_lines) == 1
        assert series_lines[0].get("stroke") == color
        assert _dash(series_lines[0]) == dash
        assert len(series_points) == sum(r["series"] == name for r in rows)
        assert all(p.get("fill") == color for p in series_points)
    _assert_legend(root, styles, "#171b26" if theme == "dark" else "#ffffff")


@pytest.mark.parametrize("fault", ["duplicate", "black", "wrong-color", "missing-dash"])
def test_legend_oracle_rejects_duplicate_or_misleading_painted_glyph(tmp_path: Path, fault: str) -> None:
    root, _ = _render(tmp_path, MULTI, "dark", 900)
    legend = _role(root, "legend")[0]
    # Require a valid painted legend before applying each independent corruption.
    isolated = ET.Element("svg")
    isolated.append(copy.deepcopy(legend))
    _assert_legend(isolated, MULTI_STYLES, "#171b26")
    symbols = [p for group in _role(isolated, "legend-symbol") for p in group.iter(SVG + "path")]
    if fault == "duplicate":
        isolated.append(copy.deepcopy(legend))
    elif fault in {"black", "wrong-color"}:
        symbols[0].set("stroke", "#000000" if fault == "black" else "#2a9d73")
    else:
        symbols[0].set("stroke-dasharray", "")
    with pytest.raises(AssertionError):
        _assert_legend(isolated, MULTI_STYLES, "#171b26")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("rows,styles", [(SINGLE, SINGLE_STYLES), (MULTI, MULTI_STYLES)], ids=["singleton", "multi"])
def test_public_vega_dashboard_does_not_split_the_line_legend(tmp_path: Path, rows: list[dict],
                                                           styles: list[tuple[str, str, list[int]]],
                                                           theme: str) -> None:
    artifact = render(rows, {"kind": "dashboard", "x": "label", "color": "series", "theme": theme,
                             "aggregation": "none", "columns": 2,
                             "charts": [{"kind": "bar", "y": "other"}, {"kind": "line", "y": "other"}]},
                      engine="vega", output_dir=tmp_path)
    folder = Path(artifact.paths[0]).parent
    root = ET.parse(folder / "chart.svg").getroot()
    legends = _role(root, "legend")
    assert len(legends) == 2, "Each panel needs one legend; the line must not export an extra global dash legend"
    isolated = ET.Element("svg")
    isolated.append(copy.deepcopy(legends[1]))
    _assert_legend(isolated, styles, "#171b26" if theme == "dark" else "#ffffff")
