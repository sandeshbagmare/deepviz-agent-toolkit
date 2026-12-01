"""Q1S fixtures for PR #94 (palette slots 4 to 6): charts with four or more series or slices."""
from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Any

SEED = 20261201
ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")
THEMES = ("light", "dark")
SPEC_SIZE = (900, 520)
NARROW_WIDTH = 240
DASHBOARD_SIZE = (1240, 900)
REGIONS = ("North", "South", "East", "West", "Central", "Online")
PRODUCTS = ("Hardware", "Software", "Services", "Support", "Training", "Cloud")
BROWSERS = {"Chrome": .46, "Safari": .21, "Edge": .12, "Firefox": .09, "Samsung Internet": .07, "Opera": .05}
COSTS = {"Compute": 48210, "Storage": 21750, "Database": 18340, "Networking": 9420, "Analytics": 7150,
         "Monitoring": 3060, "Backup": 2410, "DNS": 380}
Records = list[dict[str, Any]]


def _rng(name: str) -> random.Random:
    return random.Random(f"{SEED}-q1s-{name}")


def line6() -> tuple[Records, dict[str, Any]]:
    rng, start = _rng("line6"), date(2026, 7, 6)
    level = {"North": 5200, "South": 4300, "East": 3500, "West": 2700, "Central": 1900, "Online": 1100}
    rows = [{"week": (start + timedelta(weeks=week)).isoformat(), "region": region,
             "active_users": round(level[region] * (1 + .03 * week) * rng.uniform(.95, 1.05))}
            for week in range(13) for region in REGIONS]
    return rows, {"title": "Weekly active users by region", "x": "week", "y": "active_users", "color": "region",
                  "aggregation": "none"}


def bar6() -> tuple[Records, dict[str, Any]]:
    rng = _rng("bar6")
    base = {"Hardware": 420, "Software": 610, "Services": 380, "Support": 240, "Training": 150, "Cloud": 520}
    rows = [{"quarter": quarter, "product_line": product,
             "revenue_k": round(base[product] * (1 + .08 * index) * rng.uniform(.9, 1.1))}
            for index, quarter in enumerate(("Q1", "Q2", "Q3", "Q4")) for product in PRODUCTS]
    return rows, {"title": "Revenue by product line and quarter", "x": "quarter", "y": "revenue_k",
                  "color": "product_line", "aggregation": "none"}


def pie6() -> tuple[Records, dict[str, Any]]:
    rows = [{"browser": name, "sessions": round(184000 * share)} for name, share in BROWSERS.items()]
    return rows, {"title": "Sessions by browser, November 2026", "x": "browser", "y": "sessions",
                  "aggregation": "none"}


def treemap8() -> tuple[Records, dict[str, Any]]:
    return ([{"service": name, "cost_usd": cost} for name, cost in COSTS.items()],
            {"title": "Cloud cost by service, November 2026", "x": "service", "y": "cost_usd", "aggregation": "sum"})


BUILDERS = {"line6": ("line", line6), "bar6": ("bar", bar6), "pie6": ("pie", pie6), "treemap8": ("treemap", treemap8)}


def chart_case(case: str, theme: str, width: int) -> tuple[Records, dict[str, Any]]:
    kind, builder = BUILDERS[case]
    rows, spec = builder()
    return rows, {"kind": kind, **spec, "theme": theme, "width": width, "height": SPEC_SIZE[1]}


def dashboard_case(theme: str) -> tuple[dict[str, Records], dict[str, Any]]:
    document: dict[str, Records] = {}
    charts = []
    for case, (kind, builder) in BUILDERS.items():
        rows, spec = builder()
        document[case] = rows
        charts.append({"kind": kind, **spec, "data_path": case})
    return document, {"kind": "dashboard", "title": "Product analytics, Q3 2026", "columns": 2,
                      "width": DASHBOARD_SIZE[0], "height": DASHBOARD_SIZE[1], "theme": theme,
                      "aggregation": "none", "charts": charts}
