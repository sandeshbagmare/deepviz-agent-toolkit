# R1 #175 author observations

Author/session `ses_db1f366faffeJLTOtgToMWi9x7`. These are author observations, not independent review, a rubric score, or Q1 sign-off.

Source before: `2051136cd60e7864b7c66c4191b61a844af62b8d` (test-only on main `bf05eb9f44c95d9839a521821313e1ad64005050`). Source after: `2571ab314d2193e6707e16e8b9feb256eb8efcd0`. The before `_vega` bytes equal the original Q1 source `e353173a826cab52bae81202ff3620e47f4f2beb`.

Personally opened all 16 original HTML screenshots and all 16 native SVG-to-PNG rasters across before/after, singleton/multi, light/dark, and 900/240 widths. Also opened Q1's original dark 1920 and light 1280 dashboard screenshots and inspected the original SVG. The new native SVGs were parsed and their actual legend paths, stroke colors/dashes, text, line paths and point coordinates compared. No local renderer or browser was started.

| Fixture | Before, both themes/widths | After, both themes/widths |
| --- | --- | --- |
| Alpha / 7 / Replay singleton | One blue point at 7; two `series` headings and Replay entries, one blue circle and one black circle. The black glyph is especially weak in dark. | Same blue point at 7; one `series` heading and one blue stroke entry. The legend is beside the plot and readable at 240. |
| Zeta, Alpha, Mu / T2 then T1 | Blue dotted 7→9, orange solid 3→4, green dashed 5→2; color entries in Zeta/Alpha/Mu order, plus black circular dash entries in Alpha/Mu/Zeta order. | Same points and paths/styles/colors; one ordered Zeta/Alpha/Mu legend with corresponding blue dotted, orange solid and green dashed strokes. No black default circle. Entries fit beside the plot at 240 and 900. |

Data/counts, original native values, line SVG path geometry and stroke/color/dash attributes, and point positions/colors are identical for all eight before/after pairs. The change is native legend encoding. Scalar tick density and sparse plot space are visible as before; their separate release findings remain outside this task. Transparent bands in the native PNGs come from the existing forced SVG dimensions and are not changed here.

All 32 publication PNGs are byte-for-byte originals: maximum width 940 px, no resize, no reencoding. `image-provenance.json` in each cohort records their SHA-256, dimensions and bytes. `evidence-comparison.json` records the independent-of-product stdlib comparison. No publication image is used to claim an independent visual pass.

The first narrow RED run `47727981030` retained valid 8-failure/4-pass regression output but its capture metadata failed because the distribution was looked up as `deepviz`; the corrected name is `deepviz-agent-toolkit`. Narrow rerun `47728304333` retained the same RED result plus the complete before capture set. GREEN run `47728650206` at the final candidate records 322 passed/3 optional browser skips (Plotly, ECharts, G2 require `DEEPVIZ_BROWSER_TESTS=1`), Ruff 0, mypy 0, and eight clean offline captures. All 12 new Vega tests executed and passed. Initial mypy's missing annotation in the new test was corrected; no assertion was relaxed. The four glyph-corruption controls now require a valid uncorrupted legend before each mutation.

Independent source review and Q1 visual assessment remain pending LEAD assignment. No self-sign-off.
