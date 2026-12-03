"""R2 review coverage for radar legends and rendered ECharts text spacing."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from deepviz.engines import ECHARTS_URL, native_spec
from deepviz.models import ChartSpec
from deepviz.render import render

REPO = Path(__file__).resolve().parents[3]
RADAR_ROWS = [
    {"metric": metric, "product": product, "score": score}
    for product, scores in (("Alpha", [8, 5]), ("Beta", [4, 9]))
    for metric, score in zip(["Reliability", "Speed"], scores, strict=True)
]
LAYOUT_ROWS = [
    {"week": week, "sessions": count, "platform": platform}
    for week, values in (("W1", (12, 8)), ("W2", (16, 10)), ("W3", (20, 14)))
    for platform, count in zip(("web", "mobile"), values, strict=True)
]


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
def test_colored_radar_exposes_legend_and_exact_entries(engine: str) -> None:
    native, _, _ = native_spec(engine, RADAR_ROWS, ChartSpec(
        kind="radar", x="metric", y="score", color="product", aggregation="none",
    ))
    expected = ["Alpha", "Beta"]

    if engine == "plotly":
        assert native["layout"]["showlegend"] is True
        assert [trace["name"] for trace in native["data"]] == expected
    else:
        assert native["legend"]["show"] is True
        assert [series["name"] for series in native["series"]] == expected


def _browser_tools() -> Path | None:
    configured = os.environ.get("DEEPVIZ_BROWSER_DEPS")
    directories = ([Path(configured)] if configured else []) + [REPO, Path(sys.executable).resolve().parents[2]]
    for directory in directories:
        playwright = directory / "node_modules/playwright/package.json"
        echarts = directory / "node_modules/echarts/package.json"
        if playwright.is_file() and echarts.is_file():
            if json.loads(echarts.read_text(encoding="utf-8")).get("version") == "6.1.0":
                return directory
    return None


def test_browser_tools_uses_existing_configured_dependencies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    playwright = tmp_path / "node_modules/playwright"
    playwright.mkdir(parents=True)
    (playwright / "package.json").write_text('{"version":"1.65.1"}', encoding="utf-8")
    echarts = tmp_path / "node_modules/echarts"
    echarts.mkdir(parents=True)
    (echarts / "package.json").write_text('{"version":"6.1.0"}', encoding="utf-8")
    monkeypatch.setenv("DEEPVIZ_BROWSER_DEPS", str(tmp_path))

    assert _browser_tools() == tmp_path.resolve()


def _overlaps(first: dict, second: dict) -> bool:
    return (
        min(first["right"], second["right"]) - max(first["left"], second["left"]) > 0.5
        and min(first["bottom"], second["bottom"]) - max(first["top"], second["top"]) > 0.5
    )


@pytest.mark.integration
def test_echarts_narrow_and_wide_rendered_text_does_not_overlap(tmp_path: Path) -> None:
    tools = _browser_tools()
    if shutil.which("node") is None or tools is None:
        pytest.skip("Rendered ECharts geometry needs existing Node, Playwright/Chromium and ECharts 6.1.0")

    pages = []
    for width in (240, 900):
        artifact = render(LAYOUT_ROWS, ChartSpec(
            kind="line", title="Sessions by platform", x="week", y="sessions", color="platform",
            width=width, height=320, aggregation="none",
        ), "echarts", tmp_path / str(width))
        pages.append(next(Path(path) for path in artifact.paths if path.endswith(".html")))

    helper = REPO / "tests/browser/v1-r2-echarts-layout.mjs"
    output = tmp_path / "rendered-layout.json"
    process = subprocess.run(
        [shutil.which("node"), str(helper), str(tools), str(output), *(str(page) for page in pages)],
        capture_output=True, text=True, timeout=120, check=False,
    )
    assert process.returncode == 0, process.stderr[-3000:]
    result = json.loads(output.read_text(encoding="utf-8"))
    assert result["echarts"] == ECHARTS_URL
    assert result["blocked"] == []
    assert len(result["charts"]) == 2
    assert len(result["screenshots"]) == 2
    assert [chart["width"] for chart in result["charts"]] == [240, 900]

    from PIL import Image, ImageChops

    for chart, width, screenshot in zip(result["charts"], (240, 900), result["screenshots"], strict=True):
        assert chart["errors"] == []
        assert chart["visibility_probe"] == {
            "group_opacity": False, "transparent_fill": False, "clipped": False,
        }
        texts = chart["texts"]
        text_values = {item["text"] for item in texts}
        assert chart["page_title"] == "Sessions by platform"
        assert "Sessions by platform" not in text_values  # D-016: main's shell owns the title.
        assert {"web", "mobile", "W1", "W2", "W3"} <= text_values, (width, texts)
        assert not {"__r2_probe_group_opacity__", "__r2_probe_transparent_fill__",
                    "__r2_probe_clipped__"} & text_values, (width, texts)
        with Image.open(screenshot) as image:
            pixels = image.convert("RGB")
            for expected in ("web", "mobile", "W1", "W2", "W3"):
                label = next(item for item in texts if item["text"] == expected)
                crop = pixels.crop((int(label["left"]), int(label["top"]),
                                    int(label["right"] + 1), int(label["bottom"] + 1)))
                ink = ImageChops.difference(crop, Image.new("RGB", crop.size, "white"))
                assert ink.convert("L").point(lambda value: 255 if value > 48 else 0).getbbox(), (
                    width, expected, label,
                )
        for index, first in enumerate(texts):
            for second in texts[index + 1:]:
                assert not _overlaps(first, second), (width, first, second)
