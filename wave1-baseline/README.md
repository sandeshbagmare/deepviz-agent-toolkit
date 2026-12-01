# DASH Wave 1 baseline screenshots

Source: main 76fda1193439706278723637dc13dfccf06f10d9; fixture out/DASH/baseline/fixtures.py (300 synthetic rows); headless Chromium, offline, 0 console errors.

- `dash-echarts-light-1280x800.png` (1280x800): V1 h2 plus in-chart title; V11 summary and jsDelivr bullet under every panel; V17 900 px grid; ECharts hides 2 of 5 region labels
- `dash-echarts-dark-1280x800.png` (1280x800): V14 dark tick labels #54555a on #171b26 = 2.31:1
- `dash-antv-light-1920x1080.png` (1600x900): V17 grid uses 47% of a 1920 viewport; G2 ticks 2.66:1
- `dash-antv-dark-1280x800.png` (1280x800): G2 dark ticks 4.05:1; V1
- `dash-plotly-dark-1920-full.png` (1600x1386): Plotly at 440x200: overprinted ticks, tiny pie, invisible dark table body, heatmap x axis typed as dates
- `dash-vega-light-1280x800.png` (1280x800): DASH-4 Vega concat SVG forced to 900x520, text about 7 px; V1 titles repeated as h2 cards
- `dash-matplotlib-light-1280x800.png` (1280x800): DASH-4 eight subplots in a 900x520 figure overlap
- `single-240-light-montage.png` (1440x1304): V1 at 240 px in all 5 engines: h1, h2 and in-chart title; DASH-3 static image shrinks to about 160 px
- `v10-view-data-midword.png` (960x1200): V10 12-column View data table breaks headers and numbers mid-word
