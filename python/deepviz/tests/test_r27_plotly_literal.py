"""Literal Plotly text at native and real-browser boundaries (issue36)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from copy import deepcopy
from html import escape
from pathlib import Path

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartKind, ChartSpec
from deepviz.render import render

LINK = '<a href="https://example.invalid/r27">A</a>'
ENTITY = "&lt;b&gt; B &amp; C"
TEXT = '<b>Q" & \' Ω</b>'
TITLE = 'R27 "Ω" & <b>Title</b>'
FIELD = 'axis "Ω" & <i>X</i>'
VALUE = 'value "Ω" & <b>Y</b>'
SERIES = '<b>Group" & Ω</b>'


# Main's policy: the native payload (API/manifest) keeps the original text and the
# HTML bootstrap encodes &, < and > once at Plotly's display boundary. The browser
# test below checks the rendered DOM; these checks pin the raw native contract.
@pytest.mark.parametrize("kind,channel", [
    ("bar", "x"), ("line", "x"), ("area", "x"), ("scatter", "x"),
    ("bubble", "x"), ("box", "x"), ("violin", "x"), ("geo", "x"), ("pie", "labels"),
    ("treemap", "labels"), ("sunburst", "labels"), ("funnel", "y"), ("radar", "theta"),
])
def test_every_category_sink_keeps_literal_strings_raw(kind: ChartKind, channel: str) -> None:
    rows = [{"x": value, "y": number} for value, number in zip([LINK, ENTITY, TEXT], [3, 7, 11], strict=True)]
    original = deepcopy(rows)
    payload, _, _ = native_spec("plotly", rows, ChartSpec(kind=kind, x="x", y="y", aggregation="none"))
    expected = [LINK, ENTITY, TEXT]
    if kind == "radar":
        expected += expected[:1]
    assert rows == original
    assert payload["data"][0][channel] == expected


@pytest.mark.parametrize("xs", [[1, 2.5, 4], ["001", "002", "004"],
                               ["2026-02-01", "2026-02-02", "2026-02-04"]])
def test_coordinate_types_order_values_and_records_are_unchanged(xs: list) -> None:
    rows = [{"x": x, "y": y, "group": SERIES} for x, y in zip(xs, [3, -7, 11], strict=True)]
    original = deepcopy(rows)
    payload, _, _ = native_spec(
        "plotly", rows, ChartSpec(kind="line", x="x", y="y", color="group", aggregation="none"),
    )
    trace = payload["data"][0]
    assert rows == original
    assert trace["x"] == xs and list(map(type, trace["x"])) == list(map(type, xs))
    assert trace["y"] == [3, -7, 11]
    assert trace["name"] == SERIES


def test_heatmap_text_axes_and_geo_hover_are_literal_with_numeric_values_intact() -> None:
    heat, _, _ = native_spec("plotly", [{"x": TEXT, "y": ENTITY, "z": 7}],
                             ChartSpec(kind="heatmap", x="x", y="y", color="z"))
    geo, _, _ = native_spec("plotly", [{"lon": -30, "lat": 7, "text": TEXT}],
                            ChartSpec(kind="geo", x="lon", y="lat", color="text"))
    assert heat["data"][0]["marker"]["color"] == [7]
    assert geo["data"][0]["x"] == [-30] and geo["data"][0]["y"] == [7]
    assert heat["data"][0]["x"] == [TEXT]
    assert heat["data"][0]["y"] == [ENTITY]
    assert geo["data"][0]["text"] == [TEXT]


def test_title_fields_table_quotes_and_entities_stay_raw_in_native_payload() -> None:
    rows = [{FIELD: TEXT, VALUE: 7, "entity": ENTITY}]
    original = deepcopy(rows)
    payload, _, _ = native_spec("plotly", rows, ChartSpec(kind="table", title=TITLE, x=FIELD, y=VALUE))
    assert rows == original
    assert payload["data"][0]["header"]["values"][:2] == [FIELD, VALUE]
    assert payload["data"][0]["cells"]["values"] == [[TEXT], ["7"], [ENTITY]]
    assert payload["layout"]["title"]["text"] == TITLE
    assert payload["layout"]["xaxis"]["title"]["text"] == FIELD


@pytest.mark.parametrize("case", ["chart", "dashboard", "table", "geo", "geo-axis"])
def test_public_render_native_dom_is_exact_literal_and_inert(case: str, tmp_path: Path) -> None:
    node = shutil.which("node")
    modules = Path(os.environ.get("R27_NODE_MODULES", "node_modules")).resolve()
    if node is None or not (modules / "playwright/package.json").is_file():
        pytest.skip("Requires existing Node/Playwright/Chromium; never installs")
    if case == "table":
        rows = [{FIELD: TEXT, VALUE: 7, "entity": ENTITY}]
        child = ChartSpec(kind="table", title=TITLE, width=1400, height=500)
        literals = [FIELD, VALUE, TEXT, ENTITY]
    elif case == "geo-axis":
        # Accepted string x coordinates can still become native category ticks.
        rows = [{"lon": LINK, "lat": 7}]
        child = ChartSpec(kind="geo", x="lon", y="lat", title=TITLE, width=1400, height=500)
        literals = [LINK]
    elif case == "geo":
        rows = [{"lon": x, "lat": y, "label": label} for x, y, label in
                zip([-120, -60, 120], [10, 20, 35], [LINK, ENTITY, TEXT], strict=True)]
        child = ChartSpec(kind="geo", x="lon", y="lat", color="label", title=TITLE,
                          width=1400, height=500)
        literals = []
    else:
        rows = [{FIELD: x, VALUE: y, "series": SERIES} for x, y in
                zip([LINK, ENTITY, TEXT], [3, 7, 11], strict=True)]
        child = ChartSpec(kind="bar", x=FIELD, y=VALUE, color="series", title=TITLE,
                          aggregation="none", width=1400, height=500)
        literals = [LINK, ENTITY, TEXT, SERIES, FIELD, VALUE]
    spec = (ChartSpec(kind="dashboard", title=TITLE, charts=[child, child], columns=1, width=1400)
            if case == "dashboard" else child)
    original = deepcopy(rows)
    artifact = render(rows, spec, engine="plotly", output_dir=tmp_path / "out")
    html = next(Path(path) for path in artifact.paths if path.endswith("chart.html"))
    manifest = json.loads(next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
                          .read_text(encoding="utf-8"))
    count = 2 if case == "dashboard" else 1
    assert rows == original and all(chart["records"] == original for chart in manifest["charts"])
    assert artifact.input_count == len(rows) and artifact.output_count == len(rows) * count
    page = html.read_text(encoding="utf-8")
    assert f"<h1>{escape(TITLE)}</h1>" in page  # D-016: the page shell shows the title
    request = {"case": case, "html": str(html), "child_count": count, "literals": literals,
               "title": TITLE, "rows": rows, "hover": [LINK, ENTITY, TEXT] if case == "geo" else [],
               "hover_points": [{"x": row["lon"], "y": row["lat"]} for row in rows] if case == "geo" else [],
               "result": str(tmp_path / "browser.json"), "image": str(tmp_path / "browser.png")}
    request_file = tmp_path / "request.json"
    request_file.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    helper = Path(__file__).resolve().parents[3] / "tests/browser/r27_plotly_literal.mjs"
    process = subprocess.run([node, str(helper), str(request_file), str(modules)],
                             capture_output=True, text=True, timeout=120, check=False)
    assert process.returncode == 0, process.stderr[-3000:]
    result = json.loads((tmp_path / "browser.json").read_text(encoding="utf-8"))
    assert result["errors"] == [] and result["blocked"] == [], result
    failures = []
    table_columns = list(dict.fromkeys(key for row in rows for key in row))
    expected_table = {
        "headers": table_columns,
        "rows": [[str(row.get(key, "")) for key in table_columns] for row in rows],
    }
    for snapshot in result["snapshots"]:
        if (snapshot["anchors"] or snapshot["handlers"] or snapshot["page_anchors"]
                or snapshot["page_handlers"] or snapshot["missing"]):
            failures.append(snapshot)
        assert snapshot["fallback_tables"] == [expected_table] * count
        assert snapshot["titles"] == []  # D-016: the shell drops the in-chart title before Plotly draws
        if case == "geo":
            assert snapshot["x"] == [-120, -60, 120] and snapshot["y"] == [10, 20, 35]
    assert failures == [], failures
    if case == "geo":
        assert len(result["hover_states"]) == 3
        assert len(result["snapshots"][0]["centers"]) == len(request["hover_points"])
        for index, (snapshot, expected, point) in enumerate(zip(
            result["hover_states"], [LINK, ENTITY, TEXT], request["hover_points"], strict=True,
        )):
            assert snapshot["anchors"] == [] and snapshot["handlers"] == []
            assert snapshot["page_anchors"] == [] and snapshot["page_handlers"] == []
            assert any(expected in text for text in snapshot["hover_text"]), snapshot
            assert any(
                hovered["curveNumber"] == index and hovered["pointNumber"] == 0
                and hovered["x"] == point["x"] and hovered["y"] == point["y"]
                for hovered in snapshot["hoverdata"]
            ), snapshot["hoverdata"]
