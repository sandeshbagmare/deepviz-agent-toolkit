"""Public legends must use the same resolved dash scale as their plotted lines."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from deepviz import render

SVG = "{http://www.w3.org/2000/svg}"
DOMAINS = [(("Zeta",), ("Alpha",)), (("Zeta", "Mu"), ("Mu", "Alpha")),
           (("Mu", "Alpha"), ("Zeta", "Mu"))]
LITERAL_DOMAINS = (("Zeta ' \" \\ </script> & \u2028\u2029 fin", "\U0001f600"), ("Alpha", "\ue000"))
PALETTE = ["#386cb0", "#b85c00"]


def _role(root: ET.Element, role: str) -> list[ET.Element]:
    return [element for element in root.iter() if f"role-{role}" in element.get("class", "").split()]


def _dash(element: ET.Element) -> list[float]:
    return [float(value) for value in re.split(r"[, ]+", element.get("stroke-dasharray", "")) if value]


def _fixture(domains: tuple[tuple[str, ...], tuple[str, ...]], theme: str, width: int) -> tuple[dict, dict]:
    data = {panel: [{"x": x, "y": 1 + 2 * i + offset, "series": name}
                    for offset, x in enumerate(("T1", "T2")) for name in names]
            for i, (panel, names) in enumerate(zip(("first", "second"), domains, strict=True))}
    spec = {"kind": "dashboard", "x": "x", "y": "y", "color": "series", "aggregation": "none",
            "theme": theme, "width": width, "height": 520, "columns": 2,
            "charts": [{"kind": "line", "data_path": "first", "title": "First"},
                       {"kind": "line", "data_path": "second", "title": "Second"}]}
    return data, spec


def _public(tmp_path: Path, domains: tuple[tuple[str, ...], tuple[str, ...]],
            theme: str, width: int) -> tuple[Path, ET.Element, dict]:
    data, spec = _fixture(domains, theme, width)
    artifact = render(data, spec, engine="vega", output_dir=tmp_path)
    folder = Path(artifact.paths[0]).parent
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert [chart["records"] for chart in manifest["charts"]] == [data["first"], data["second"]]
    assert artifact.output_count == len(data["first"]) + len(data["second"])
    for child, panel in zip(manifest["native_specs"], ("first", "second"), strict=True):
        assert [(row["_x"], row["_y"], row["_color"]) for row in child["data"]["values"]] == [
            (row["x"], row["y"], row["series"]) for row in data[panel]
        ]
    return folder, ET.parse(folder / "chart.svg").getroot(), manifest


def _assert_resolved(root: ET.Element, domains: tuple[tuple[str, ...], tuple[str, ...]]) -> None:
    panels = [element for element in _role(root, "scope")
              if any(re.fullmatch(r"concat_\d+_group", name) for name in element.get("class", "").split())]
    assert len(panels) == 2
    for panel, identities in zip(panels, domains, strict=True):
        legends = _role(panel, "legend")
        assert len(legends) == 1
        labels = [text.text for group in _role(legends[0], "legend-label") for text in group.iter(SVG + "text")]
        assert labels == list(identities)
        glyphs = [path for group in _role(legends[0], "legend-symbol") for path in group.iter(SVG + "path")]
        lines = [path for group in _role(panel, "mark") if "mark-line" in group.get("class", "").split()
                 for path in group.iter(SVG + "path")]
        points = [path for group in _role(panel, "mark") if "mark-symbol" in group.get("class", "").split()
                  for path in group.iter(SVG + "path")]
        assert len(glyphs) == len(lines) == len(identities)
        assert len(points) == 2 * len(identities)
        for identity, glyph, color in zip(identities, glyphs, PALETTE[:len(identities)], strict=True):
            matching = [line for line in lines if line.get("aria-label", "").endswith(f"series: {identity}")]
            assert len(matching) == 1
            line = matching[0]
            assert glyph.get("stroke") == line.get("stroke") == color
            assert _dash(glyph) == _dash(line), f"{identity!r}: legend dash disagrees with resolved painted line"
            assert "A" not in glyph.get("d", "").upper()
            assert glyph.get("opacity", "1") == "1"


@pytest.mark.parametrize("domains", DOMAINS, ids=["disjoint", "overlap", "overlap-reordered"])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [900, 240])
def test_public_line_panels_match_resolved_dash_scale(tmp_path: Path,
                                                    domains: tuple[tuple[str, ...], tuple[str, ...]],
                                                    theme: str, width: int) -> None:
    _, root, _ = _public(tmp_path, domains, theme, width)
    _assert_resolved(root, domains)


def test_literal_series_identities_remain_data_in_resolved_legend(tmp_path: Path) -> None:
    folder, root, manifest = _public(tmp_path, LITERAL_DOMAINS, "dark", 900)
    _assert_resolved(root, LITERAL_DOMAINS)
    assert all(element.tag in {SVG + "svg", SVG + "g", SVG + "rect", SVG + "path", SVG + "line", SVG + "text"}
               for element in root.iter())
    assert "<script" not in (folder / "chart.html").read_text(encoding="utf-8").lower()
    # The compiler owns executable expressions; identities stay literal data and SVG text.
    expressions = [child["encoding"]["color"]["legend"]["encoding"]["symbols"]["strokeDash"]
                   for child in manifest["native_specs"]]
    assert all(name not in json.dumps(expression, ensure_ascii=False)
               for expression in expressions for domain in LITERAL_DOMAINS for name in domain)
