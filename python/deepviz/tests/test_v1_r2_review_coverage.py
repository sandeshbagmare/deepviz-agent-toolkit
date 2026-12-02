"""R2 review coverage for radar legends and rendered ECharts text spacing."""
from __future__ import annotations

import json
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
        # ECharts derives legend entries from the named series when legend.data is omitted.
        assert [series["name"] for series in native["series"]] == expected


def _browser_tools() -> Path | None:
    for directory in (REPO, Path(sys.executable).resolve().parents[2]):
        playwright = directory / "node_modules/playwright/package.json"
        echarts = directory / "node_modules/echarts/package.json"
        if playwright.is_file() and echarts.is_file():
            if json.loads(echarts.read_text(encoding="utf-8")).get("version") == "6.1.0":
                return directory
    return None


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
    assert [chart["width"] for chart in result["charts"]] == [240, 900]

    for chart, width in zip(result["charts"], (240, 900), strict=True):
        assert chart["errors"] == []
        texts = chart["texts"]
        text_values = {item["text"] for item in texts}
        assert {"Sessions by platform", "web", "mobile", "W1", "W2", "W3"} <= text_values, (width, texts)
        for index, first in enumerate(texts):
            for second in texts[index + 1:]:
                assert not _overlaps(first, second), (width, first, second)
