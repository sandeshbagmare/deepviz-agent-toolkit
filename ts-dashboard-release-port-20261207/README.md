# TS dashboard release port — browser evidence

Before/after captures for the exact source commits in `capture-metadata.json`, generated in Node 24.22.3 / Chromium 159.0.8154.6 with pinned ECharts and Plotly bundle hashes recorded in the report. Each published PNG is a proportional browser-canvas copy no wider than 1,600 px and no larger than 300 KB. Original full-size PNGs and per-render observations remain in the linked exact-head Actions artifacts.

The 1280 and 1920 outputs show the intended max aggregation, per-child mapping/theme inheritance and capped grid sizing. At 320 viewport / 240px chart content, the ECharts pie still truncates outside labels (`No...`, `S`, `...`). This material readability issue is intentionally disclosed for Q1/lead review. These are author captures, not an independent visual sign-off or scorecard.
