"""R3: G2 gauge value and range (V3), funnel stage values (#104) and box medians (#109).

The payload checks run everywhere. The browser checks read the G2 scene in Chromium through
v1_r3_g2_probe.cjs, as test_v1_r3_g2_essentials.py does, and skip without Node, Playwright or G2.
Each kind is checked on both themes at 900 x 520 and at 240 x 320.
"""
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
    INTERNAL,
    PROBE,
    _canvas,
    _chart,
    _contrast,
    _disjoint,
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
        "gauge": ([{"metric": "CPU load", "percent": 72}], {"kind": "gauge", "x": "metric", "y": "percent"}),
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


@pytest.mark.parametrize("value,target,text", [(72, 72, "72"), (37.25, 37.25, "37.25"), (130, 100, "130"),
                                               (-5, 0, "-5")])
def test_gauge_payload_is_the_native_g2_gauge_with_its_value_and_range(value, target, text):
    native = _payload([{"metric": "CPU load", "percent": value}], kind="gauge", x="metric", y="percent")
    assert native["type"] == "gauge"
    # The arc stays inside the 0 to 100 range; the printed value is the input value.
    assert native["data"] == {"value": {"target": target, "total": 100, "name": "percent"}}
    assert native["style"]["textText"] == text
    assert native["legend"] is False and native["axis"]["x"] is False and native["axis"]["y"]["title"] is False
    assert native["scale"]["color"]["range"][0] == "#386cb0"


def test_funnel_payload_hides_the_value_axis_and_labels_each_stage_in_input_order():
    native = _payload([{"stage": stage, "users": users} for stage, users in STAGES],
                      kind="funnel", x="stage", y="users")
    assert native["axis"]["y"] is False
    assert [(row["_x"], row["_label"]) for row in native["data"]] == [(stage, f"{users:,}") for stage, users in STAGES]
    assert native["labels"][0]["text"] == "_label"


def test_funnel_payload_keeps_input_order_when_values_do_not_decrease():
    # D-029: a decreasing fixture cannot tell input order from a value sort; this input can.
    stages = [("Trial", 100), ("Paid", 120), ("Renewed", 80)]
    native = _payload([{"stage": stage, "users": users} for stage, users in stages],
                      kind="funnel", x="stage", y="users")
    assert [(row["_x"], row["_label"]) for row in native["data"]] == [(stage, str(users)) for stage, users in stages]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_box_payload_outline_contrasts_with_its_fill_and_the_background(theme):
    style = _payload(_deliveries(), kind="box", x="carrier", y="days", theme=theme)["style"]
    background = BACKGROUND[theme]
    fill = _painted_color({"fill": style["fill"], "fillOpacity": style["fillOpacity"]}, background)
    # The median is part of the outline path, so it is as visible as the outline is against the fill.
    assert _contrast(_hex(style["stroke"]), fill) >= 4.5
    assert _contrast(_hex(style["stroke"]), background) >= 4.5


@pytest.fixture(scope="module")
def observed(tmp_path_factory):
    tools = _tools()
    if shutil.which("node") is None or tools is None:
        pytest.skip("Real G2 browser checks need Node, Playwright/Chromium and @antv/g2 5.4.8; no install")
    root = tmp_path_factory.mktemp("g2-gauge-funnel-box")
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


@pytest.mark.parametrize("name", _named("gauge"))
def test_gauge_draws_its_value_and_the_range_ends(observed, name):
    chart, painted = _chart(observed, name)
    texts = _texts(chart)
    value = [text for text in texts if text["text"] == "72"]
    assert len(value) == 1, [text["text"] for text in texts]
    _readable(value[0], chart, painted, name)
    assert float(value[0]["fontSize"] or 0) >= 16
    ticks = [text for text in texts if re.fullmatch(r"\d+", text["text"]) and text is not value[0]]
    assert {"0", "100"} <= {text["text"] for text in ticks}, [text["text"] for text in texts]
    for index, text in enumerate(ticks):
        _readable(text, chart, painted, name)
        assert all(_disjoint(text["box"], other["box"]) for other in ticks[index + 1:] + value), text
    assert not ({"Value", "Remaining", "target", "total", "score"} | INTERNAL).intersection(
        text["text"] for text in texts)


@pytest.mark.parametrize("name", _named("funnel"))
def test_funnel_prints_each_stage_value_in_input_order_without_a_value_axis(observed, name):
    chart, painted = _chart(observed, name)
    texts = _texts(chart)
    values = {f"{users:,}": stage for stage, users in STAGES}
    labels = [text for text in texts if text["text"] in values]
    assert sorted(text["text"] for text in labels) == sorted(values), [text["text"] for text in texts]
    for text in labels:
        _readable(text, chart, painted, name)
    # No quantitative axis: the only numbers on the chart are the stage values.
    assert sorted(text["text"] for text in texts if re.fullmatch(r"[\d,.]+", text["text"])) == sorted(values)
    # D-007: stages keep input order from the top, and each value sits on its stage's row.
    rows = sorted(labels, key=lambda text: text["box"]["y"])
    assert [values[text["text"]] for text in rows] == [stage for stage, _ in STAGES]
    stages = {text["text"]: text for text in texts if text["text"] in values.values()}
    for text in labels:
        centre = text["box"]["y"] + text["box"]["height"] / 2
        stage = stages.get(values[text["text"]])
        if stage is not None:
            assert stage["box"]["y"] <= centre <= stage["box"]["y"] + stage["box"]["height"], (text, stage)


@pytest.mark.parametrize("name", _named("box"))
def test_box_median_and_whiskers_contrast_with_the_fill_and_background(observed, name):
    chart, _ = _chart(observed, name)
    background = BACKGROUND["dark" if "dark" in name else "light"]
    boxes = [mark for mark in chart["marks"] if mark.get("stroke") and mark["box"]["width"] > 4]
    assert len(boxes) == 3, boxes
    for mark in boxes:
        # The probe omits attributes G2 leaves unset (JSON drops undefined values).
        fill = _painted_color({"fill": mark.get("fill"), "fillOpacity": mark.get("fillOpacity"),
                               "opacity": mark.get("opacity")}, background)
        assert _contrast(_hex(mark["stroke"]), fill) >= 4.5, mark
        assert _contrast(_hex(mark["stroke"]), background) >= 4.5, mark
        assert float(mark.get("lineWidth") or 1) >= 1.5, mark
