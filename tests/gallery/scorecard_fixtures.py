"""Deterministic, realistic fixtures for the visual scorecard (issue #23).

Each case is plain records plus a ChartSpec dictionary built from a fixed seed, so
every render is reproducible. Distribution kinds get many observations per category,
time series use ISO dates, geo uses real longitude/latitude pairs and the dashboard
selects its panels from one nested JSON document with ``data_path``.
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

SEED = 20261201
ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")
KINDS = ("bar", "line", "scatter", "area", "pie", "heatmap", "histogram", "box", "violin",
         "bubble", "radar", "treemap", "sunburst", "funnel", "gauge", "geo", "table")
THEMES = ("light", "dark")
SPEC_SIZE = (900, 520)
NARROW_WIDTH = 240
DASHBOARD_SIZE = (1240, 900)
Records = list[dict[str, Any]]


def _rng(name: str) -> random.Random:
    return random.Random(f"{SEED}-{name}")


def _bar() -> tuple[Records, dict[str, Any]]:
    rng, regions = _rng("bar"), ("North", "South", "East", "West", "Central")
    scale = {"North": 1.0, "South": 0.8, "East": 1.35, "West": 0.6, "Central": 1.1}
    rows = [{"order_id": f"Q3-{i:04d}", "region": regions[i % 5],
             "revenue": round(rng.uniform(800, 4800) * scale[regions[i % 5]])} for i in range(600)]
    return rows, {"title": "Revenue by region, Q3 2026", "x": "region", "y": "revenue", "aggregation": "sum"}


def _line() -> tuple[Records, dict[str, Any]]:
    rng, start = _rng("line"), date(2026, 1, 5)
    base, growth = {"Web": 42000, "iOS": 26000, "Android": 31000}, {"Web": 180, "iOS": 420, "Android": 260}
    rows = [{"week": (start + timedelta(weeks=week)).isoformat(), "platform": platform,
             "sessions": round((level + growth[platform] * week) * (1 + 0.06 * math.sin(week / 26 * 2 * math.pi))
                               * rng.uniform(0.96, 1.04))}
            for week in range(26) for platform, level in base.items()]
    return rows, {"title": "Weekly sessions by platform", "x": "week", "y": "sessions", "color": "platform",
                  "aggregation": "none"}


def _area() -> tuple[Records, dict[str, Any]]:
    rng, rows = _rng("area"), []
    for day in range(60):
        when = date(2026, 9, 1) + timedelta(days=day)
        solar = max(2.0, 14 + 6 * math.cos(day / 60 * math.pi) + rng.gauss(0, 2.2))
        grid = (22 if when.weekday() >= 5 else 31) + rng.gauss(0, 2.5)
        rows += [{"date": when.isoformat(), "source": "Solar", "kwh": round(solar, 1)},
                 {"date": when.isoformat(), "source": "Grid", "kwh": round(grid, 1)}]
    return rows, {"title": "Daily energy use by source", "x": "date", "y": "kwh", "color": "source",
                  "aggregation": "none"}


def _scatter() -> tuple[Records, dict[str, Any]]:
    rng, rows = _rng("scatter"), []
    for channel, ratio in {"Search": 3.1, "Social": 1.8, "Display": 1.2}.items():
        for index in range(50):
            spend = rng.uniform(500, 20000)
            rows.append({"campaign": f"{channel[:2].upper()}-{index + 1:02d}", "channel": channel,
                         "spend_usd": round(spend), "revenue_usd": round(spend * ratio * rng.lognormvariate(0, .25))})
    return rows, {"title": "Ad spend vs attributed revenue", "x": "spend_usd", "y": "revenue_usd",
                  "color": "channel", "aggregation": "none"}


def _bubble() -> tuple[Records, dict[str, Any]]:
    rng, rows = _rng("bubble"), []
    for store_format, (footfall, conversion) in {"Mall": (4200, 18), "High street": (2600, 24),
                                                 "Outlet": (1500, 31)}.items():
        for index in range(10):
            traffic, rate = round(footfall * rng.uniform(.55, 1.45)), round(conversion * rng.uniform(.7, 1.3), 1)
            rows.append({"store": f"{store_format} {index + 1}", "format": store_format, "daily_footfall": traffic,
                         "conversion_pct": rate, "revenue_k": round(traffic * rate * .0135, 1)})
    return rows, {"title": "Store footfall vs conversion (size: monthly revenue)", "x": "daily_footfall",
                  "y": "conversion_pct", "size": "revenue_k", "color": "format", "aggregation": "none"}


def _pie() -> tuple[Records, dict[str, Any]]:
    rng = _rng("pie")
    share = {"Organic search": .41, "Direct": .23, "Referral": .14, "Social": .12, "Email": .10}
    rows = [{"day": (date(2026, 11, 23) + timedelta(days=day)).isoformat(), "source": source,
             "sessions": round(9000 * weight * rng.uniform(.9, 1.1))}
            for day in range(7) for source, weight in share.items()]
    return rows, {"title": "Sessions by traffic source, last 7 days", "x": "source", "y": "sessions",
                  "aggregation": "sum"}


def _heatmap() -> tuple[Records, dict[str, Any]]:
    rng, rows = _rng("heatmap"), []
    for index, day in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
        weekend = index >= 5
        for hour in range(24):
            lunch = math.exp(-((hour - 12.5) / 2.2) ** 2) * (.6 if weekend else 1)
            evening = math.exp(-((hour - 19.5) / 2.0) ** 2) * (1.4 if weekend else 1)
            rows.append({"hour": f"{hour:02d}", "weekday": day,
                         "orders": round((4 + 60 * lunch + 75 * evening) * rng.uniform(.85, 1.15))})
    return rows, {"title": "Orders by weekday and hour", "x": "hour", "y": "weekday", "color": "orders",
                  "aggregation": "sum"}


def _histogram() -> tuple[Records, dict[str, Any]]:
    rng = _rng("histogram")
    rows = [{"request_id": index, "latency_ms": round(rng.lognormvariate(math.log(180), .45), 1)}
            for index in range(1000)]
    return rows, {"title": "API response time distribution", "x": "latency_ms", "aggregation": "none"}


def _box() -> tuple[Records, dict[str, Any]]:
    rng, rows = _rng("box"), []
    for carrier, (mean, sd) in {"Ground": (5.0, 1.2), "Express": (2.0, .45), "Freight": (7.5, 2.4),
                                "Local": (1.3, .35)}.items():
        rows += [{"shipment": f"{carrier[:2].upper()}{index:03d}", "carrier": carrier,
                  "days": round(max(.3, rng.gauss(mean, sd)), 1)} for index in range(80)]
    rows += [{"shipment": "GR900", "carrier": "Ground", "days": 12.5},
             {"shipment": "EX900", "carrier": "Express", "days": 6.0}]
    return rows, {"title": "Delivery time by carrier", "x": "carrier", "y": "days", "aggregation": "none"}


def _violin() -> tuple[Records, dict[str, Any]]:
    rng, rows = _rng("violin"), []
    for _ in range(150):
        mobile = rng.gauss(3.2, 1.0) if rng.random() < .6 else rng.gauss(14, 3.0)
        rows += [{"device": "Desktop", "minutes": round(rng.lognormvariate(math.log(11), .5), 1)},
                 {"device": "Mobile", "minutes": round(max(.2, mobile), 1)},
                 {"device": "Tablet", "minutes": round(max(.5, rng.gauss(8.5, 2.2)), 1)}]
    return rows, {"title": "Session length by device", "x": "device", "y": "minutes", "aggregation": "none"}


def _radar() -> tuple[Records, dict[str, Any]]:
    metrics = ("Performance", "Battery life", "Display", "Keyboard", "Portability", "Value")
    products = {"Aero 14": (88, 71, 92, 64, 85, 58), "Nimbus 15": (76, 89, 70, 82, 61, 84)}
    rows = [{"metric": metric, "product": product, "score": score}
            for product, scores in products.items() for metric, score in zip(metrics, scores, strict=True)]
    return rows, {"title": "Laptop review scores", "x": "metric", "y": "score", "color": "product",
                  "aggregation": "none"}


def _treemap() -> tuple[Records, dict[str, Any]]:
    costs = {"Compute": 48210, "Storage": 21750, "Database": 18340, "Networking": 9420, "Analytics": 7150,
             "Monitoring": 3060, "Backup": 2410, "DNS": 380}
    return ([{"service": name, "cost_usd": cost} for name, cost in costs.items()],
            {"title": "Cloud cost by service, November 2026", "x": "service", "y": "cost_usd", "aggregation": "sum"})


def _sunburst() -> tuple[Records, dict[str, Any]]:
    heads = {"Engineering": 142, "Sales": 87, "Support": 54, "Marketing": 31, "Finance": 18, "Legal": 7}
    return ([{"department": name, "headcount": count} for name, count in heads.items()],
            {"title": "Headcount by department", "x": "department", "y": "headcount", "aggregation": "sum"})


def _funnel() -> tuple[Records, dict[str, Any]]:
    stages = {"Viewed product": 48200, "Added to cart": 15930, "Started checkout": 9810,
              "Entered payment": 7350, "Purchased": 6120}
    return ([{"stage": name, "users": users} for name, users in stages.items()],
            {"title": "Checkout funnel, November 2026", "x": "stage", "y": "users", "aggregation": "none"})


def _gauge() -> tuple[Records, dict[str, Any]]:
    return ([{"metric": "Q4 sales target", "attainment_pct": 72.4}],
            {"title": "Q4 sales target attainment", "x": "metric", "y": "attainment_pct", "aggregation": "none"})


CITIES = (
    ("London", -0.13, 51.51, "Europe"), ("Paris", 2.35, 48.86, "Europe"), ("Berlin", 13.40, 52.52, "Europe"),
    ("Madrid", -3.70, 40.42, "Europe"), ("Moscow", 37.62, 55.76, "Europe"), ("Reykjavik", -21.94, 64.15, "Europe"),
    ("New York", -74.01, 40.71, "North America"), ("Los Angeles", -118.24, 34.05, "North America"),
    ("Chicago", -87.63, 41.88, "North America"), ("Toronto", -79.38, 43.65, "North America"),
    ("Mexico City", -99.13, 19.43, "North America"), ("Anchorage", -149.90, 61.22, "North America"),
    ("Sao Paulo", -46.63, -23.55, "South America"), ("Buenos Aires", -58.38, -34.60, "South America"),
    ("Lima", -77.04, -12.05, "South America"), ("Bogota", -74.07, 4.71, "South America"),
    ("Cairo", 31.24, 30.04, "Africa"), ("Lagos", 3.38, 6.52, "Africa"), ("Nairobi", 36.82, -1.29, "Africa"),
    ("Johannesburg", 28.05, -26.20, "Africa"), ("Tokyo", 139.69, 35.69, "Asia"), ("Seoul", 126.98, 37.57, "Asia"),
    ("Beijing", 116.41, 39.90, "Asia"), ("Mumbai", 72.88, 19.08, "Asia"), ("Singapore", 103.82, 1.35, "Asia"),
    ("Dubai", 55.27, 25.20, "Asia"), ("Bangkok", 100.50, 13.76, "Asia"), ("Sydney", 151.21, -33.87, "Oceania"),
    ("Auckland", 174.76, -36.85, "Oceania"), ("Perth", 115.86, -31.95, "Oceania"),
)


def _geo() -> tuple[Records, dict[str, Any]]:
    rows = [{"station": name, "longitude": lon, "latitude": lat, "continent": continent}
            for name, lon, lat, continent in CITIES]
    return rows, {"title": "Weather stations", "x": "longitude", "y": "latitude", "color": "continent",
                  "aggregation": "none"}


def _table() -> tuple[Records, dict[str, Any]]:
    columns = ("product", "category", "units_sold", "revenue_usd", "return_rate_pct")
    values = (("Ergonomic wireless keyboard (UK layout)", "Peripherals", 18240, 1276800, 2.1),
              ("27-inch 4K monitor, height-adjustable stand", "Displays", 6115, 2445985, 3.4),
              ("Noise-cancelling headset", "Audio", 9930, 1588800, 4.8),
              ("USB-C docking station", "Accessories", 12480, 1497600, 1.7),
              ('Laptop sleeve 14"', "Accessories", 21300, 532500, 0.9),
              ("1080p webcam with privacy shutter", "Peripherals", 14050, 983500, 2.6),
              ("Mechanical keyboard, brown switches", "Peripherals", 7720, 849200, 1.9),
              ("Portable SSD 2 TB", "Storage", 10360, 1554000, 1.2))
    rows = [dict(zip(columns, row, strict=True)) for row in values]
    return rows, {"title": "Top products by revenue, Q3 2026", "aggregation": "none"}


_BUILDERS: dict[str, Callable[[], tuple[Records, dict[str, Any]]]] = {
    "bar": _bar, "line": _line, "scatter": _scatter, "area": _area, "pie": _pie, "heatmap": _heatmap,
    "histogram": _histogram, "box": _box, "violin": _violin, "bubble": _bubble, "radar": _radar,
    "treemap": _treemap, "sunburst": _sunburst, "funnel": _funnel, "gauge": _gauge, "geo": _geo, "table": _table,
}


def chart_case(kind: str, theme: str, width: int = SPEC_SIZE[0]) -> tuple[Records, dict[str, Any]]:
    """Fresh records and spec for one kind; narrow variants change only the width."""
    if kind not in _BUILDERS or theme not in THEMES:
        raise ValueError(f"Unknown case {kind!r}/{theme!r}")
    rows, spec = _BUILDERS[kind]()
    return rows, {"kind": kind, **spec, "theme": theme, "width": width, "height": SPEC_SIZE[1]}


def dashboard_case(theme: str) -> tuple[dict[str, Records], dict[str, Any]]:
    """One nested JSON document; each panel selects its own records with data_path."""
    rng, regions = _rng("dashboard"), ("North", "South", "East", "West", "Central")
    channels = ("Online", "In store", "Phone")
    orders = [{"order_id": index, "region": regions[index % 5], "channel": rng.choices(channels, (6, 3, 1))[0],
               "order_value": round(rng.lognormvariate(math.log(62), .55), 2)} for index in range(600)]
    weekly = [{"week": (date(2026, 7, 6) + timedelta(weeks=week)).isoformat(),
               "revenue": round(41000 + 900 * week + rng.gauss(0, 2500))} for week in range(13)]
    stores = [{"store": f"{region} flagship", "region": region, "orders": 9000 - 1100 * index,
               "revenue_usd": 560000 - 61000 * index} for index, region in enumerate(regions)]
    document = {"weekly": weekly, "orders": orders, "stores": stores,
                "kpi": [{"metric": "Quarter target", "attainment_pct": 81.6}]}
    charts = [
        {"kind": "line", "title": "Weekly revenue", "data_path": "weekly", "x": "week", "y": "revenue"},
        {"kind": "bar", "title": "Revenue by region", "data_path": "orders", "x": "region", "y": "order_value",
         "aggregation": "sum"},
        {"kind": "gauge", "title": "Quarter target attainment", "data_path": "kpi", "x": "metric",
         "y": "attainment_pct"},
        {"kind": "pie", "title": "Orders by channel", "data_path": "orders", "x": "channel", "aggregation": "count"},
        {"kind": "histogram", "title": "Order value distribution", "data_path": "orders", "x": "order_value"},
        {"kind": "table", "title": "Top stores", "data_path": "stores"},
    ]
    return document, {"kind": "dashboard", "title": "Store operations, Q3 2026", "columns": 3,
                      "width": DASHBOARD_SIZE[0], "height": DASHBOARD_SIZE[1], "theme": theme,
                      "aggregation": "none", "charts": charts}


def _quantiles(values: list[float]) -> list[float]:
    ordered = sorted(values)
    result = []
    for share in (0, .25, .5, .75, 1):
        position = share * (len(ordered) - 1)
        low = math.floor(position)
        high = min(low + 1, len(ordered) - 1)
        result.append(ordered[low] + (ordered[high] - ordered[low]) * (position - low))
    return result


def expected(kind: str) -> dict[str, Any]:
    """Independent oracle (plain Python, no renderer code) for the values a chart must show."""
    rows, spec = _BUILDERS[kind]()
    x, y = spec.get("x"), spec.get("y")
    if kind in {"bar", "pie", "treemap", "sunburst"}:
        totals: dict[str, float] = {}
        for row in rows:
            totals[row[x]] = totals.get(row[x], 0) + row[y]
        return {"totals": totals, "grand_total": sum(totals.values())}
    if kind in {"box", "violin"}:
        groups: dict[str, list[float]] = {}
        for row in rows:
            groups.setdefault(row[x], []).append(row[y])
        return {"count": {name: len(v) for name, v in groups.items()},
                "five_number": {name: [round(q, 3) for q in _quantiles(v)] for name, v in groups.items()}}
    if kind == "histogram":
        values = [row[x] for row in rows]
        return {"count": len(values), "min": min(values), "max": max(values),
                "bins": min(20, max(1, math.ceil(math.sqrt(len(values)))))}
    if kind == "heatmap":
        cells = [row[spec["color"]] for row in rows]
        return {"cells": len(cells), "min": min(cells), "max": max(cells)}
    if kind == "gauge":
        return {"value": rows[0][y], "range": [0, 100]}
    return {"records": len(rows), "first": rows[0], "last": rows[-1]}
