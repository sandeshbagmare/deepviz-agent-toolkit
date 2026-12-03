# PR #120 — current-main integration sample

Code SHA: `6b60e306e57390ac05ac32294312194bbfd095c6`.
Base main: `7dc593159dcfc7ca354a84f5542ba1691bc1d649`.
Observer: existing independent Q1 `out/Q1S-SOL-2/capture.py`, unchanged.
Inspector: LEAD / `ses_dcc206f35ffecK9hQVqYFpBRo6`, not an author of this product change.

This is bounded integration evidence after updating the previously reviewed shell PR onto current main. It supplements the original 122-load Q1 sign-off under D-022. It is not a new release-wide rubric, a full dashboard acceptance run, or a waiver of existing renderer defects.

## Checks

- Conflict-free two-parent main update, no new authored changes: the PR's own changed lines/files are identical before/after. `pr120-d022.json` records the exact parents, resulting tree and change fingerprint.
- Source-bound focused tests at the exact code SHA: **287 passed, 6 skipped**, 29.25 seconds. The six browser-gated skips are not passes. The source import was checked inside the isolated verification worktree; no shared editable install was changed. This does not count as an installed-package consumer test.
- **14 fresh renders / 14 actual Chromium loads / 24 original screenshots**, all fulfilled or static-image ready. Zero console errors, page errors, failed requests, render errors, horizontal overflow or reported mid-word breaks in this limited synthetic sample.
- Two-bar controls: every Python engine, both themes, chart size 240 × 240. Manifest/table values are North **30** and South **20**. Tables are also captured opened.
- Static-table interaction: Matplotlib and Vega, both themes, 900 × 520, **2,000 × 3** source records. Full manifest rows remain 2,000. The images visibly say **Showing 20 of 2,000 rows** (Matplotlib) and **Showing 22 of 2,000 rows** (Vega); the warnings also disclose the preview. The native table fix from #153 remains intact.
- Seven contact sheets were opened and inspected, covering every original screenshot. All are at most 1,600 px wide and below 130 KB. Plotly's individual light opened-table screenshot was also opened to inspect its two bars directly.

## What the images show

### Matplotlib

One in-image title, with the accessible companion h1 reduced to a 1 × 1 px screen-reader element. Blue bars remain 30/20, axis text is legible in both themes, and opened data headers/numbers remain whole. The 2,000-row table retains its first 20 rows and explicit preview caption; no numeric cell splitting or crash is visible.

### Plotly

One page h1 and no second in-chart title. North/South bars and opened-table values remain 30/20. The existing oversized native margins/tiny narrow plot remain visible and are not accepted away by this shell integration.

### Vega

One in-image title and a 1 × 1 px accessible h1. The 30/20 bars retain their category labels, and disclosure tables match the data. The static table shows 22 rows, an explicit preview notice and intact service/latency/error-rate values in both themes.

### ECharts

One page title, one page-wide network note and matching 30/20 bars/data. Dark tick labels remain too dim on the dark surface: this is an existing renderer blocker, not a new shell pass for contrast.

### G2

One page title, one network note and matching 30/20 bars/data. Existing light/dark tick contrast limitations remain. No new data/title/disclosure regression was observed in this sample.

## Measurement limitation

The older observer's `h1.visible` boolean only checks one legacy clipping representation, so it reports true for the screen-reader h1 too. The actual recorded 1 × 1 px h1 bounds and the opened screenshots establish that static companion titles are visually hidden. No claim relies on that boolean alone.

## Not done

No full suite, install/build, browser test suite, scale run, TypeScript rerun, package-consumer rerun or final-SHA release acceptance was run locally for this bounded sample. CI is separately bound to the PR head. No issue was closed and no release/tag/package was published by generating these files.

## Verified merge outcome

LEAD merged #120 with `--squash --match-head-commit 6b60e306e57390ac05ac32294312194bbfd095c6`. The resulting main is **`b1fbe64272edea3b8dc95e4ae63f5e27559d786b`**, with parent `7dc593159dcfc7ca354a84f5542ba1691bc1d649`. Its tree **`757bb16048de993eaaf3665a152eed5ae8441a34`** is identical to the verified candidate tree.

A fresh non-author source-bound focused run on that exact merged main exited 0: **287 passed / 6 skipped / 0 failed**, **32.28 s**. It used a unique `pt-main` basetemp with cacheprovider disabled and verified the source import inside the isolated worktree. This is not an installed-consumer run; the six skips remain skips.

Both official workflows then completed successfully on the exact merged SHA: Python **47186433252**, npm **47186433284**. Their artifacts have not yet been audited here. These images were rendered from the candidate SHA, not rerendered on main; the identical tree is explicitly verified. This completes the bounded #120 integration/delivery gate, not the full release matrix. The project remains **release NO-GO** pending other fixes and final acceptance. No issue was closed, branch deleted, tag/release created, or registry package published.
