"""R1 regression: an x-less Vega violin estimates one density within chart bounds."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from deepviz.render import render


@pytest.mark.parametrize("width", [900, 240])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_vega_violin_without_x_uses_one_density_and_requested_bounds(width: int, theme: str, tmp_path: Path) -> None:
    rows = [{"latency_ms": value} for value in range(101)]
    artifact = render(rows, {
        "kind": "violin", "y": "latency_ms", "aggregation": "none", "width": width, "theme": theme,
    }, engine="vega", output_dir=tmp_path)
    manifest_path = next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    native = manifest["native_specs"][0]

    assert len(native["data"]["values"]) == 101
    assert [row["_y"] for row in native["data"]["values"]] == list(range(101))
    density, = [transform for transform in native["transform"] if "density" in transform]
    assert density == {"density": "_y", "as": ["value", "density"]}
    assert "column" not in native["encoding"]
    assert native["width"] == max(100, width - 100)
    assert native["width"] != 40

    svg_path = next(Path(path) for path in artifact.paths if path.endswith(".svg"))
    svg = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    assert float(svg.attrib["width"].removesuffix("px")) == pytest.approx(width)
    assert float(svg.attrib["height"].removesuffix("px")) == pytest.approx(520)
