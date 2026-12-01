# Author visual observations — PR153 at 9693c5cf85d0eecba6c6f750db6daa41121ce149

Session ses_dcd8ae32fffeori0AmshJseYgt. Actual public render and offline Chromium, 18 cases, exit0/zero console errors/page errors/failed requests. Source assertion and import-path assertion in capture.py. **Not independent sign-off.** Contact sheets preserve full image dimensions, no rescaling.

## Small tables (each engine, theme and width is a separate capture)

- Matplotlib light and dark at900/427/240px: inspected SVG captures and corresponding Agg PNGs in sheet-matplotlib-light.png/dark.png. All8 product rows present;18240,1276800,2.1 and the other integer/decimal strings remain whole. Text columns/headers wrap without row or cell overlap. Titles stay visible; dark foreground/grid visible on dark surface. R1-20 author check passes for these fixtures; narrow type is smaller, not a global readability waiver.
- Vega light and dark at900/427/240px: inspected sheet-vega-light.png/dark.png. All8 rows in source order, numeric strings preserved and columns separated; narrow text wraps. Title fully inside requested image, light/dark text visible. R1-36 author check passes for these fixtures, not a claim about every possible table schema.

## Actual 2000-row tables

- Matplotlib light and dark SVG captures: inspected sheet-matplotlib-2000-svg.png. Header/service/p95_ms/error_rate clear, first20 rows svc-0000..0019 with complete numbers, title inside bounds. Footer clearly says Showing20of2,000rows (with spaces in image); warnings say Static table: Showing20of2,000rows. No dense 2000-row artist stack. D030 author check passes for measured fixture.
- Vega light and dark SVG captures: inspected sheet-vega-2000-svg.png. First22 rows svc-0000..0021, whole numbers and visible title/footer Showing22of2,000rows; matching warnings. No row-domain sort stack overflow. R1-40/D030 author check passes for this actual2000x3 input.
- Both engines/light+dark HTML: inspected sheet-*-2000-html.png. Same bounded static chart and footer visible. DOM independently records2000 tbody rows, firstsvc-0000/80.0/0.0 and lastsvc-1999/728.6/0.0088, no horizontal page overflow. Full data retained, but the current base's static companion is not the future D015 open-shell-table implementation.

## Dashboard/title compatibility

- Inspected matplotlib-dashboard-light-svg.png and vega-dashboard-light-svg.png at actual fixture1240x900. Parent Store operations,Q32026 and all six child titles are visible; Top stores table has all5 complete rows and integers. Gauge81.6 remains visible. No title-shape compatibility regression found in this fixture; unchanged light/dark shared title tests pass in the1622-pass affected run.
- This is not a fresh full dashboard scorecard or proof at1280x800/1920x1080. Independent Q1S checks remain required.

## Existing limits explicitly not fixed by this PR

- Inspected sheet-narrow-html.png: at240px viewport the shell displays the static image at120px width. This is the already-recorded R1-39/DASH issue, not an infrastructure fault and not called a pass. Static image itself uses its requested240px width.
- Current base still has duplicate shell/in-image headings in static HTML (D016/DASH). No global shell/layout/title rewrite performed.
- Browser evidence is author-run, not independent. Shared-process render range0.734–8.724s; cold timing attempt denied at703MB and remains not run unless separately recorded later. CI's existing1xfail stays explicit.
