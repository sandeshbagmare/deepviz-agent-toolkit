# DASH PR 2 (shell) evidence

Before: main code (Wave 1 baseline run-20261201-115640, 76fda119; v10-before rendered from main code). After: v1/dash/shell at 6813d955 (product code identical to head 1629e7ee).
Fixture out/DASH/baseline/fixtures.py (300 synthetic rows); headless Chromium, Playwright 1.65.2, offline, ECharts 6.1.0 and G2 5.4.8 local. After: 40 page loads, 0 console or page errors, 0 failed or unexpected requests.

- pr2-dash-*: 8-panel dashboard, before row and after row, 5 engines.
- pr2-single240-*: bar and line at 240 px, before and after.
- pr2-v10-before/after: 12-column View data table (browser test fixture), opened, Matplotlib companion page at 1280x800.
