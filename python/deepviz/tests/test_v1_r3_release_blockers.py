"""R3 release blockers: G2 funnel values (#104) and readable box medians (#109)."""
from __future__ import annotations

import json
import random
import re
import shutil
import subprocess

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec
from deepviz.render import render
from test_v1_r3_g2_essentials import (
    BACKGROUND,
    PROBE,
    _canvas,
    _chart,
    _contrast,
    _hex,
    _inside,
    _painted_color,
    _texts,
    _tools,
)

STAGES = [("Viewed product", 48200), ("Added to cart", 15930), ("Started checkout", 9810),
          ("Entered payment", 7350), ("Purchased", 6120)]
SIZES = {"": (900, 520), "-narrow": (240, 320)}


def _deliveries() -> list[dict]:
    rng = random.Random(1)
    return [{"carrier": carrier, "days": round(rng.gauss(mean, spread), 1)}
            for carrier, mean, spread in (("Ground", 5, 1.5), ("Express", 2, .5), ("Freight", 8, 2.5))
            for _ in range(80)]


def _cases() -> dict[str, tuple[list[dict], dict]]:
    kinds = {
        "funnel": ([{"stage": stage, "users": users} for stage, users in STAGES],
                   {"kind": "funnel", "x": "stage", "y": "users"}),
        "box": (_deliveries(), {"kind": "box", "x": "carrier", "y": "days"}),
    }
    return {f"{kind}-{theme}{suffix}": (rows, {**fields, "theme": theme, "width": width, "height": height})
            for kind, (rows, fields) in kinds.items() for theme in ("light", "dark")
            for suffix, (width, height) in SIZES.items()}


def _named(prefix: str) -> list[str]:
    return [name for name in _cases() if name.startswith(prefix)]


def _payload(rows: list[dict], **fields) -> dict:
    native, _, _ = native_spec("antv", rows, ChartSpec(**fields))
    json.dumps(native, allow_nan=False)
    return native


def test_funnel_labels_values_in_input_order_without_a_quantitative_axis() -> None:
    stages = [("Trial", 11000), ("Paid", 12000), ("Renewed", 8000)]
    native = _payload([{"stage": stage, "users": users} for stage, users in stages],
                      kind="funnel", x="stage", y="users")
    assert native["axis"]["y"] is False
    assert [(row["_x"], row["_y"], row["_label"]) for row in native["data"]] == [
        ("Trial", 11000, "11,000"), ("Paid", 12000, "12,000"), ("Renewed", 8000, "8,000")]
    assert native["labels"][0]["text"] == "_label"
    assert native["transform"] == [{"type": "symmetryY"}]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_box_payload_preserves_quartiles_and_uses_a_contrasting_outline(theme: str) -> None:
    native = _payload([{"group": "A", "value": value} for value in [5, 1, 4, 2, 3]],
                      kind="box", x="group", y="value", theme=theme)
    assert native["data"] == [{"_x": "A", "_y": [1.0, 2.0, 3.0, 4.0, 5.0]}]
    style = native["style"]
    assert style["fillOpacity"] == .5
    assert style["lineWidth"] >= 1.5
    fill = _painted_color({"fill": style["fill"], "fillOpacity": style["fillOpacity"]}, BACKGROUND[theme])
    assert _contrast(_hex(style["stroke"]), fill) >= 4.5
    assert _contrast(_hex(style["stroke"]), BACKGROUND[theme]) >= 4.5


@pytest.fixture(scope="module")
def observed(tmp_path_factory):
    tools = _tools()
    if shutil.which("node") is None or tools is None:
        pytest.skip("Real G2 browser checks need Node, Playwright/Chromium and @antv/g2 5.4.8; no install")
    root = tmp_path_factory.mktemp("g2-release-blockers")
    pages = {}
    for name, (rows, fields) in _cases().items():
        artifact = render(rows, {"title": "R3 " + name, "aggregation": "none", **fields}, "antv", root / name)
        pages[name] = next(path for path in artifact.paths if path.endswith(".html"))
    (root / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    result = root / "observed.json"
    subprocess.run(["node", str(PROBE), str(root / "pages.json"), str(tools), str(result)],
                   check=True, timeout=600)
    return json.loads(result.read_text(encoding="utf-8"))["cases"]


def _readable(text: dict, chart: dict, painted: list[str], name: str) -> None:
    background = BACKGROUND["dark" if "dark" in name else "light"]
    assert text["text"] in painted, text
    assert _inside(text["box"], _canvas(chart)), text
    assert _contrast(_painted_color(text, background), background) >= 4.5, text


@pytest.mark.parametrize("name", _named("funnel"))
def test_funnel_draws_each_value_with_stages_in_input_order(observed, name):
    chart, painted = _chart(observed, name)
    texts = _texts(chart)
    values = {f"{users:,}": stage for stage, users in STAGES}
    labels = [text for text in texts if text["text"] in values]
    assert sorted(text["text"] for text in labels) == sorted(values), [text["text"] for text in texts]
    for text in labels:
        _readable(text, chart, painted, name)
    assert sorted(text["text"] for text in texts if re.fullmatch(r"[\d,.]+", text["text"])) == sorted(values)
    rows = sorted(labels, key=lambda text: text["box"]["y"])
    assert [values[text["text"]] for text in rows] == [stage for stage, _ in STAGES]
    stage_names = [stage for stage, _ in STAGES]
    stage_labels = [text for text in texts if text["text"] in stage_names]
    assert sorted(text["text"] for text in stage_labels) == sorted(stage_names), [
        text["text"] for text in texts
    ]
    stages = {text["text"]: text for text in stage_labels}
    for text in labels:
        centre = text["box"]["y"] + text["box"]["height"] / 2
        stage = stages[values[text["text"]]]
        assert stage["box"]["y"] <= centre <= stage["box"]["y"] + stage["box"]["height"], (text, stage)


@pytest.mark.parametrize("name", _named("box"))
def test_box_medians_and_whiskers_contrast_with_fill_and_background(observed, name):
    chart, _ = _chart(observed, name)
    background = BACKGROUND["dark" if "dark" in name else "light"]
    boxes = [mark for mark in chart["marks"] if mark.get("stroke") and mark["box"]["width"] > 4]
    assert len(boxes) == 3, boxes
    for mark in boxes:
        fill = _painted_color({"fill": mark.get("fill"), "fillOpacity": mark.get("fillOpacity"),
                               "opacity": mark.get("opacity")}, background)
        assert _contrast(_hex(mark["stroke"]), fill) >= 4.5, mark
        assert _contrast(_hex(mark["stroke"]), background) >= 4.5, mark
        assert float(mark.get("lineWidth") or 1) >= 1.5, mark
