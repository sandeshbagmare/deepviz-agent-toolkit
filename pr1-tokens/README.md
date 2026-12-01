# DASH PR 1 (tokens) evidence

Source before: main 76fda1193439706278723637dc13dfccf06f10d9 (dashboards, bar and line singles: Wave 1 run run-20261201-115640; pie6 singles: wave2/pr1-before).
Source after: v1/dash/tokens 4dd6d1ebed2a091cc43c9d20ec2c87df50d68708 (wave2/pr1-after).
Fixture: out/DASH/baseline/fixtures.py (300 synthetic rows). Headless Chromium via Playwright 1.65.2, offline context, ECharts 6.1.0 and G2 5.4.8 from local node_modules.
60 page loads for this PR: 0 console errors, 0 page errors, 0 failed or unexpected requests.

- pr1-palette-cvd.png: PALETTE before and after under Machado 2009 CVD simulation, worst CIEDE2000 pair.
- pr1-single240-{light,dark}.png: 240 px single charts, pie with 6 endpoints (all palette slots), bar, line.
- pr1-dash-{light,dark}-{1280x800,1920x1080}.png: 8-panel dashboard, before row and after row, 5 engines.
