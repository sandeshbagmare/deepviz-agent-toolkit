# PR 3: dashboard sizing (DASH-4, R1-39, D-031)

Before: `v1/dash/table-panel` 8ed6c74a9b92562e7d13b17fba34f981d9d8ab0a (#121). After: `v1/dash/sizing` 4b3aa8d76dfffbf3149f59dd30b1c7f5b775e887 (product code identical to the PR head; the later amend only adds a test).
Fixture: 300 synthetic service rows, the 8-panel "Checkout service health" dashboard (900 x 520 parent, 2 columns), Windows, headless Chromium via Playwright 1.65.2, offline context, ECharts 6.1.0 and G2 5.4.8 from local node_modules. 40 dashboard page loads (before and after): 0 console errors, 0 page errors, 0 failed requests; HTML engines "fulfilled", static pages "static-loaded".

- `pr3-dash-<theme>-<w>x<h>.png`: full-page shots, one column per engine, before row and after row, scaled to 315 px wide.
- `pr3-static-<theme>-1280.png`: the top-left 790 x 520 px of the 1280 x 800 view of the Vega and Matplotlib dashboards at 1:1, to compare text size.
- `pr3-r139-companion-240.png`: the static companion page of a 900 x 520 bar chart in a 240 x 400 viewport (image 200 px wide before, 224 px after).
