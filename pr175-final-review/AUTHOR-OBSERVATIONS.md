# R1 #175 final candidate author observations

Source `db463383bd72cb75ac8ce4fbffd3fc71b1994f54`, including main `d95bd95b0ad5c668b9a72b94a37f4a766a45c167`. Author/session `ses_db1f366faffeJLTOtgToMWi9x7`. Independent review and Q1 sign-off remain pending LEAD assignment. No author rubric score.

The first `2571ab3` candidate merged the standalone color/dash legends but left an extra global dash legend in a public dashboard. Added real dashboard regressions at `59b716491d9f74f36f4ae91e75d70e7d7c436f5a` exposed this: run `47729761850`, 4 failed / 12 passed, 1.80 s. Those failures remain retained; the earlier standalone-only GREEN is historical. Final encoding keeps the original dash scale and paints its dash pattern in the native color legend; the redundant dash legend is disabled. Both standalone and dashboard cases now pass.

Final run `47730891347`, runner source `09ae6175db3e09192d8c2596860f3b8d1e049aed`: 326 passed / 3 skipped in 13.50 s; Ruff exit 0; mypy exit 0 (2 files). All 16 new tests executed. Skips are the existing optional Plotly, ECharts, G2 browser tests requiring `DEEPVIZ_BROWSER_TESTS=1`; the real Vega captures ran with the installed offline browser. No new test skip.

Personally opened all 10 final original HTML screenshots and all 10 final SVG-to-PNG native rasters, alongside all 8 original before screenshots and all 8 before native rasters. Parsed the final actual SVG legend paths/text/styles and compared records/counts/native values and line/point geometry with before. These opens include both themes and 900/240 widths for one and three series, plus both themes of the frozen original Alpha/12/7/Replay bar+line mappings. The extra dashboard uses the original object as direct mapping input on current main; it is not a new claim about the separate DASH stream replay fix. No DASH capture or fixture was modified.

| Case | Observation on final originals |
| --- | --- |
| Singleton, light/dark, 900/240 | One blue point at 7, one `series` heading and one blue stroke beside Replay. No duplicate black circle. The legend fits beside the plot at minimum width. |
| Zeta/Alpha/Mu, light/dark, 900/240 | Same blue dotted 7→9, orange solid 3→4, green dashed 5→2. One legend, Zeta/Alpha/Mu order, with corresponding colored dash glyphs. No second black circle list. |
| Original bar/line, light/dark, 1280 viewport | Bar reaches 12 and point sits at 7; each panel has one useful native legend, the line's entry blue. Dense scalar ticks, sparse layout and current-main companion heading copies remain visible and belong to separate findings. |

Exact eight paired standalone artifacts retain identical records, normalized native values, input/output counts, actual SVG line path geometry/colors/dashes and point coordinates/colors. All 36 before/final publication PNGs are byte-for-byte originals, no resize or reencoding; maximum width 1280 and maximum bytes below 300000, checked from PNG headers and hashes. Full source/import/package versions, fixture hashes, per-file hashes and immutable source pins are retained. The original Q1 dark 1920 and light 1280 dashboard screenshots were also opened; their source `_vega` bytes equal the initial baseline. The earlier 1600px Q1 publication copy was not used for original contrast measurements.

Local free RAM initially 0.325 GiB. No local product import/test/build/browser/install/lint/type command, no child session, no main push, merge, release, closure, deletion or settings change. The branch was rebased onto CORE #173's main update and only this own branch was pushed with `--force-with-lease`.
