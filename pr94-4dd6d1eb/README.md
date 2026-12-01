# Q1S visual sign-off evidence for PR #94 at 4dd6d1ebed2a091cc43c9d20ec2c87df50d68708

Before: main 3cf81b69602ee22bcb151828c28142eaf128a006. After: PR head 4dd6d1ebed2a091cc43c9d20ec2c87df50d68708.
Cases (tools/q1s_cases.py): line6 (6 series), bar6 (6 series, grouped), pie6 (6 slices), treemap8 (8 tiles), dash4 (2x2 dashboard of the four),
5 Python engines x light and dark, charts at 900x520 and 240 px wide, dashboards at 1280x800 and 1920x1080.
Rendered with tools/q1s_render.py, captured with Q1's tests/gallery/scorecard.py capture step (origin/v1/q1/baseline ef5aad73, offline Chromium 159,
pinned ECharts 6.1.0 and G2 5.4.8 served locally): 200 captures, 0 console errors, 0 page errors, 0 failed requests, 0 horizontal overflow.

- sheets/<engine>-<theme>-charts.png: rows line6, bar6, pie6, treemap8; columns base spec, head spec, base 240, head 240 (chart element crop).
- sheets/echarts-dash4-1280-full.png, matplotlib-dash4-1280-full.png: full page, base | head, light and dark.
- sheets/all-dash4-<theme>-1920-head.png: head dashboards of all engines at 1920x1080.
- sheets/<plotly|vega|antv>-dash4-1280.png: first panel row, base | head.
- cvd/: screenshot | protanopia | deuteranopia (Machado et al. 2009, severity 1.0, linear sRGB), before and after.
- pixels.md, pixels-summary.txt, pixels.json: pixel diff, palette slots found in pixels, contrast vs adjacent surface, min CIEDE2000 per vision.
- scores.md: rubric scores before -> after with notes.