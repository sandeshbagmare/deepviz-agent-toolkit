"""R1 Wave 1 findings for the Matplotlib engine (IDs from the R1 Wave 1 journal).

Each test names one finding and asserts the behavior the release rubric asks for. They
fail on 76fda119 until the matching fix lands; the proportional-area test is a guard
that the bubble fix must keep passing.
"""
from __future__ import annotations

import math
import random
from itertools import pairwise

import pytest
from deepviz.engines import PALETTE, _colors, matplotlib_figure
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_hex, to_rgb
from matplotlib.text import Text

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_GAP_PX = 3


def _orders() -> list[dict]:
    rng = random.Random(7)
    return [{"month": month, "region": region, "revenue": round(base * 250 * (0.7 + 0.6 * rng.random()), 2)}
            for month, base in zip(MONTHS, [12, 18, 15, 21, 24, 19, 27, 30, 26, 22, 28, 35], strict=True)
            for region in ("North", "South", "East", "West") for _ in range(6)]


def _services() -> list[dict]:
    rng = random.Random(11)
    return [{"service": name, "latency_ms": round(rng.lognormvariate(math.log(mu), sigma), 1)}
            for name, mu, sigma in (("auth", 80, .3), ("search", 140, .45), ("checkout", 220, .35),
                                    ("profile", 95, .6)) for _ in range(80)]


def _people() -> list[dict]:
    rng = random.Random(5)
    rows = []
    for cohort, (height, weight) in (("Cohort A", (165, 62)), ("Cohort B", (178, 78))):
        for _ in range(90):
            h = rng.gauss(height, 7)
            rows.append({"height_cm": round(h, 1), "cohort": cohort,
                         "weight_kg": round(weight + .9 * (h - height) + rng.gauss(0, 6), 1)})
    return rows


WORLD = [{"country": name, "continent": continent, "gdp_k": gdp, "life": life, "population_m": pop}
         for name, continent, gdp, life, pop in [
             ("Japan", "Asia", 34.0, 84.5, 124.5), ("India", "Asia", 2.5, 70.8, 1428.6),
             ("China", "Asia", 12.6, 78.6, 1410.7), ("Germany", "Europe", 52.7, 81.0, 84.5),
             ("Norway", "Europe", 87.9, 83.2, 5.5), ("Nigeria", "Africa", 1.6, 53.6, 223.8),
             ("Kenya", "Africa", 2.0, 62.1, 55.1), ("Brazil", "Americas", 10.0, 75.8, 216.4),
             ("United States", "Americas", 81.7, 77.4, 334.9), ("Australia", "Oceania", 64.7, 83.3, 26.6)]]
OFFICES = [{"city": name, "lon": lon, "lat": lat, "region": region} for name, lon, lat, region in [
    ("Tokyo", 139.69, 35.69, "Asia"), ("Delhi", 77.21, 28.61, "Asia"), ("London", -0.13, 51.51, "Europe"),
    ("Berlin", 13.40, 52.52, "Europe"), ("Lagos", 3.38, 6.52, "Africa"), ("Cairo", 31.24, 30.04, "Africa"),
    ("New York", -74.01, 40.71, "Americas"), ("Sao Paulo", -46.63, -23.55, "Americas"),
    ("Sydney", 151.21, -33.87, "Oceania")]]
FUNNEL = [{"stage": name, "users": value} for name, value in [
    ("Visited", 12000), ("Signed up", 5200), ("Activated", 2600), ("Subscribed", 900), ("Renewed", 420)]]
BUDGET = [{"department": name, "budget": value} for name, value in [
    ("Engineering", 4_200_000), ("Sales", 2_600_000), ("Marketing", 1_500_000), ("Support", 900_000),
    ("Finance", 650_000), ("HR", 480_000), ("Legal", 320_000), ("Facilities", 260_000)]]
STATUS = [
    {"service": "auth", "owner": "Identity team", "p95_ms": 112.4, "error_rate": 0.0012, "notes": "Healthy"},
    {"service": "search", "owner": "Discovery", "p95_ms": 248.9, "error_rate": 0.0041,
     "notes": "Index rebuild scheduled for Friday night"},
    {"service": "checkout", "owner": "Payments", "p95_ms": 391.0, "error_rate": 0.0107,
     "notes": "Elevated errors from the card processor since 09:40 UTC"},
    {"service": "profile", "owner": "Accounts", "p95_ms": 135.7, "error_rate": 0.0009, "notes": "Healthy"},
    {"service": "recommendations", "owner": "Personalization", "p95_ms": 512.3, "error_rate": 0.0058,
     "notes": "Model v42 rollout at 25 percent"},
]


def _luminance(color) -> float:
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in to_rgb(color)]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first, second) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.fixture
def draw():
    figures = []

    def render(rows: list[dict], **settings):
        chart = ChartSpec(**settings)
        figure, _ = matplotlib_figure([(normalize(rows, chart).records, chart)])
        figure.canvas.draw()
        figures.append(figure)
        return figure, chart

    yield render
    for figure in figures:
        figure.clear()


def _collisions(figure, axis) -> list[tuple[str, str]]:
    """Adjacent x tick labels closer than a 3 px gap (perpendicular spacing for rotated text)."""
    renderer = figure.canvas.get_renderer()
    labels = [label for label in axis.get_xticklabels() if label.get_text()]
    found = []
    for left, right in pairwise(labels):
        distance = abs(axis.transData.transform((right.get_position()[0], 0))[0]
                       - axis.transData.transform((left.get_position()[0], 0))[0])
        sizes = [renderer.get_text_width_height_descent(label.get_text(), label.get_fontproperties(), ismath=False)
                 for label in (left, right)]
        angle = math.radians(left.get_rotation())
        if abs(math.sin(angle)) < 1e-6:
            clear = distance >= (sizes[0][0] + sizes[1][0]) / 2 + _GAP_PX
        else:
            clear = distance * abs(math.sin(angle)) >= max(size[1] for size in sizes) + _GAP_PX
        if not clear:
            found.append((left.get_text(), right.get_text()))
    return found


@pytest.mark.parametrize("width", [240, 427, 900])
def test_r1_2_month_tick_labels_never_collide(draw, width):
    figure, _ = draw(_orders(), kind="bar", x="month", y="revenue", aggregation="sum", width=width, height=300)
    assert _collisions(figure, figure.axes[0]) == []


def test_r1_2_short_category_labels_do_not_collide_at_minimum_width(draw):
    figure, _ = draw(_orders(), kind="bar", x="region", aggregation="count", width=240, height=300)
    assert _collisions(figure, figure.axes[0]) == []


@pytest.mark.parametrize("kind,settings", [
    ("bar", {"x": "month", "y": "revenue", "color": "region", "aggregation": "sum"}),
    ("heatmap", {"x": "month", "y": "region", "color": "revenue"}),
])
def test_r1_3_title_stays_inside_the_figure_at_minimum_width(draw, kind, settings):
    figure, _ = draw(_orders(), kind=kind, title="Revenue by month and region", width=240, height=300, **settings)
    box = figure.axes[0].title.get_window_extent(figure.canvas.get_renderer())
    assert box.x0 >= 0 and box.x1 <= figure.bbox.width, (box.x0, box.x1, figure.bbox.width)


def test_r1_4_legend_does_not_cover_points_at_minimum_width(draw):
    figure, _ = draw(_people(), kind="scatter", x="height_cm", y="weight_kg", color="cohort", width=240, height=300)
    axis = figure.axes[0]
    legend = axis.get_legend().get_window_extent(figure.canvas.get_renderer())
    covered = [tuple(point) for collection in axis.collections
               for point in collection.get_offset_transform().transform(collection.get_offsets())
               if legend.contains(*point)]
    assert covered == []


def test_r1_6_bubble_markers_scale_to_the_plot_not_to_raw_size_values(draw):
    figure, _ = draw(WORLD, kind="bubble", x="gdp_k", y="life", size="population_m", color="continent")
    axis = figure.axes[0]
    box = axis.get_window_extent(figure.canvas.get_renderer())
    diameters = [math.sqrt(size) * figure.dpi / 72 for collection in axis.collections
                 for size in collection.get_sizes()]
    assert max(diameters) <= 0.2 * min(box.width, box.height), (max(diameters), box.width, box.height)


def test_r1_6_guard_bubble_marker_areas_stay_proportional_to_the_size_field(draw):
    figure, _ = draw(WORLD, kind="bubble", x="gdp_k", y="life", size="population_m", color="continent")
    pairs = []
    for collection, group in zip(figure.axes[0].collections, ["Asia", "Europe", "Africa", "Americas", "Oceania"],
                                 strict=True):
        values = [row["population_m"] for row in WORLD if row["continent"] == group]
        pairs.extend(zip(values, collection.get_sizes(), strict=True))
    largest_value, largest_area = max(pairs)
    for value, area in pairs:
        if value / largest_value >= 0.05:  # tiny values may get a visible minimum size
            assert area / largest_area == pytest.approx(value / largest_value, rel=0.01)


def test_r1_8_heatmap_color_scale_names_its_measure(draw):
    figure, _ = draw(_orders(), kind="heatmap", x="month", y="region", color="revenue")
    assert "revenue" in figure.axes[1].get_ylabel().lower()


def test_r1_9_histogram_x_axis_names_the_binned_field(draw):
    figure, _ = draw(_services(), kind="histogram", x="latency_ms")
    assert "latency_ms" in figure.axes[0].get_xlabel()


@pytest.mark.parametrize("kind", ["box", "violin"])
def test_r1_10_distribution_axes_are_titled(draw, kind):
    figure, _ = draw(_services(), kind=kind, x="service", y="latency_ms", aggregation="none")
    axis = figure.axes[0]
    assert "service" in axis.get_xlabel() and "latency_ms" in axis.get_ylabel()


def test_r1_11_dark_box_whiskers_caps_edges_and_outliers_are_visible(draw):
    figure, chart = draw(_services(), kind="box", x="service", y="latency_ms", aggregation="none", theme="dark")
    background = _colors(chart)[0]
    axis = figure.axes[0]
    weak = []
    for line in axis.lines:
        if line.get_linestyle() not in {"None", "none", ""} and _contrast(line.get_color(), background) < 3:
            weak.append(("line", to_hex(line.get_color())))
        if line.get_marker() not in {"None", "none", "", None} and len(line.get_xdata()):
            if _contrast(line.get_markeredgecolor(), background) < 3:
                weak.append(("outlier", to_hex(line.get_markeredgecolor())))
    for patch in axis.patches:
        if _contrast(patch.get_edgecolor(), background) < 3 and _contrast(patch.get_facecolor(), background) < 3:
            weak.append(("box", to_hex(patch.get_edgecolor())))
    assert weak == []


def test_r1_12_box_median_line_contrasts_with_the_box_fill(draw):
    figure, _ = draw(_services(), kind="box", x="service", y="latency_ms", aggregation="none")
    axis = figure.axes[0]
    assert axis.patches
    for patch in axis.patches:
        xs, ys = patch.get_path().vertices[:, 0], patch.get_path().vertices[:, 1]
        medians = [line for line in axis.lines
                   if len(line.get_xdata()) == 2 and len(set(line.get_ydata())) == 1
                   and min(xs) - 1e-6 <= min(line.get_xdata()) and max(line.get_xdata()) <= max(xs) + 1e-6
                   and min(ys) < line.get_ydata()[0] < max(ys)]
        assert len(medians) == 1
        assert _contrast(medians[0].get_color(), patch.get_facecolor()) >= 3, (
            to_hex(medians[0].get_color()), to_hex(patch.get_facecolor()))


def test_r1_13_violin_bodies_use_the_shared_palette(draw):
    figure, _ = draw(_services(), kind="violin", x="service", y="latency_ms", aggregation="none")
    bodies = [c for c in figure.axes[0].collections if isinstance(c, PolyCollection)]
    assert bodies
    assert {to_hex(body.get_facecolor()[0][:3]) for body in bodies} == {PALETTE[0].lower()}


def test_r1_14_treemap_labels_fit_inside_their_tiles(draw):
    figure, _ = draw(BUDGET, kind="treemap", x="department", y="budget")
    axis = figure.axes[0]
    renderer = figure.canvas.get_renderer()
    tiles = [patch.get_window_extent(renderer) for patch in axis.patches]
    overflow = []
    for text, tile in zip(axis.texts, tiles, strict=True):
        box = text.get_window_extent(renderer)
        if text.get_visible() and text.get_text().strip() and (box.x0 < tile.x0 - 1 or box.x1 > tile.x1 + 1):
            overflow.append(text.get_text().replace("\n", " "))
    assert overflow == []


def test_r1_15_large_values_are_not_shown_in_scientific_notation(draw):
    figure, _ = draw(BUDGET, kind="treemap", x="department", y="budget")
    texts = [text.get_text() for text in figure.findobj(Text) if text.get_text()]
    assert not [text for text in texts if "e+" in text]


def test_r1_16_funnel_labels_each_stage_with_its_value(draw):
    figure, _ = draw(FUNNEL, kind="funnel", x="stage", y="users")
    texts = " ".join(text.get_text() for text in figure.axes[0].texts)
    missing = [value for value in (12000, 5200, 2600, 900, 420)
               if f"{value:,}" not in texts and str(value) not in texts]
    assert missing == []


def test_r1_16_funnel_x_axis_does_not_present_bar_positions_as_values(draw):
    figure, _ = draw(FUNNEL, kind="funnel", x="stage", y="users")
    axis = figure.axes[0]
    shown = [label.get_text() for label in axis.get_xticklabels() if label.get_text() and label.get_visible()]
    assert not (axis.xaxis.get_visible() and shown), shown


def test_r1_17_gauge_labels_its_fixed_0_to_100_range(draw):
    figure, _ = draw([{"metric": "CPU", "utilization": 72}], kind="gauge", x="metric", y="utilization")
    texts = {text.get_text() for text in figure.findobj(Text) if text.get_visible()}
    assert {"0", "100"} <= texts


def test_r1_18_dark_geo_axis_titles_use_the_theme_text_color(draw):
    figure, chart = draw(OFFICES, kind="geo", x="lon", y="lat", color="region", theme="dark")
    background = _colors(chart)[0]
    axis = figure.axes[0]
    for label in (axis.xaxis.label, axis.yaxis.label):
        assert label.get_text()
        assert _contrast(label.get_color(), background) >= 4.5, (label.get_text(), to_hex(label.get_color()))


def test_r1_20_table_cells_show_every_value_whole(draw):
    figure, _ = draw(STATUS, kind="table", width=427, height=300)
    renderer = figure.canvas.get_renderer()
    table = figure.axes[0].tables[0]
    problems = []
    for (row, _column), cell in table.get_celld().items():
        text = cell.get_text()
        value = text.get_text()
        if row > 0 and "\n" in value and value.replace(".", "", 1).replace("\n", "").isdigit():
            problems.append(("number split", value))
        box, frame = text.get_window_extent(renderer), cell.get_window_extent(renderer)
        if box.x1 > frame.x1 + 1 or box.x0 < frame.x0 - 1:
            problems.append(("overflows cell", value.replace("\n", " ")))
    assert problems == []


def test_v2_count_bar_y_axis_names_the_count(draw):
    figure, _ = draw(_orders(), kind="bar", x="region", aggregation="count")
    assert "count" in figure.axes[0].get_ylabel().lower()


def test_v2_sum_bar_y_axis_names_the_aggregation(draw):
    figure, _ = draw(_orders(), kind="bar", x="month", y="revenue", aggregation="sum")
    label = figure.axes[0].get_ylabel().lower()
    assert "sum" in label and "revenue" in label
