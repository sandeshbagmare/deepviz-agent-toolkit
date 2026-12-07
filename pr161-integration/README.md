# PR #161 — R3 integration and pixel correction

Author evidence, not independent review or Q1 sign-off. Never merge this evidence branch.

- Final product: `94dd6241eac4c8c43020cea26978fd56757f7988` on main base `e4ef5a71f7c1e594886b3f10ed19eca0325ac382`.
- Before correction: `3fb116319bdc4f93953fbfb8564c7c97b6bae919`, already integrated with the DASH shell from main `506ad2f2d16ad5102de95805ee89411908203646`.
- RED: [47718892273](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47718892273), 22 failures, zero errors/skips, 4.309 s. The four covered Solar-outline checks find zero exact blue pixels; twelve painted-text checks fail contrast; six native opacity checks fail.
- GREEN: [47719500098](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47719500098), 22 passed, zero failures/errors/skips, 4.399 s. Affected checks: 51 passed, 1 retained strict radar xfail, 9 ECharts cases deselected, 12.679 s. Scoped Ruff/mypy pass.
- Python 3.12.16, Playwright 1.65.2, Chromium 159.0.8154.6, G2 5.4.8. Runtime SHA-256 `7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412` checked before offline routing. This does not certify SRI or #112.

The same new regression assertions are used at RED and GREEN. Production changes only set native x/y tick-label opacity to 1 and give existing area outline marks `zIndex=1`, above all low-opacity fills. Source/first-seen series order and values remain unchanged. See [ownership.json](ownership.json), [capture-audit.json](capture-audit.json), and original logs/JUnit/source pins in each cohort.

Captured pytest logs/JUnit retain their original traceback whitespace. Evidence whitespace checking excludes those verbatim outputs; product diffs and authored evidence files are checked normally.

## Original captures, opened by R3

The actual chart sizes are 900×520 and 240×520; original full-page PNGs are 940×900 and 280×900. No image was resized, recompressed or redrawn. All 24 images are under 78 KB. All twelve final captures have fulfilled readiness, zero console/page/failed-request/render errors, and zero horizontal overflow.

| Kind/theme | Before 900 | After 900 | Before 240 | After 240 |
| --- | --- | --- | --- | --- |
| Area/light | [PNG](before-3fb1163/shots/antv-area-light-spec.png) | [PNG](after-94dd624/shots/antv-area-light-spec.png) | [PNG](before-3fb1163/shots/antv-area-light-narrow.png) | [PNG](after-94dd624/shots/antv-area-light-narrow.png) |
| Area/dark | [PNG](before-3fb1163/shots/antv-area-dark-spec.png) | [PNG](after-94dd624/shots/antv-area-dark-spec.png) | [PNG](before-3fb1163/shots/antv-area-dark-narrow.png) | [PNG](after-94dd624/shots/antv-area-dark-narrow.png) |
| Box/light | [PNG](before-3fb1163/shots/antv-box-light-spec.png) | [PNG](after-94dd624/shots/antv-box-light-spec.png) | [PNG](before-3fb1163/shots/antv-box-light-narrow.png) | [PNG](after-94dd624/shots/antv-box-light-narrow.png) |
| Box/dark | [PNG](before-3fb1163/shots/antv-box-dark-spec.png) | [PNG](after-94dd624/shots/antv-box-dark-spec.png) | [PNG](before-3fb1163/shots/antv-box-dark-narrow.png) | [PNG](after-94dd624/shots/antv-box-dark-narrow.png) |
| Funnel/light | [PNG](before-3fb1163/shots/antv-funnel-light-spec.png) | [PNG](after-94dd624/shots/antv-funnel-light-spec.png) | [PNG](before-3fb1163/shots/antv-funnel-light-narrow.png) | [PNG](after-94dd624/shots/antv-funnel-light-narrow.png) |
| Funnel/dark | [PNG](before-3fb1163/shots/antv-funnel-dark-spec.png) | [PNG](after-94dd624/shots/antv-funnel-dark-spec.png) | [PNG](before-3fb1163/shots/antv-funnel-dark-narrow.png) | [PNG](after-94dd624/shots/antv-funnel-dark-narrow.png) |

Visual observations: Solar is visibly blue and Grid amber after the fix at both sizes/themes. The audited plot interiors contain 1,991 / 1,733 / 1,953 / 1,723 exact Solar-blue pixels (light wide/narrow, dark wide/narrow), with zero pixels of the old covered-outline color `#586884` there. Recorded ticks now paint at alpha 1; foreground/surface contrast is 14.6271:1 light and 15.1705:1 dark. The one-title shell is preserved. Minimum-width date/category ticks rotate; the originals show their full labels. Box medians/whiskers remain visible; all funnel stage names and values remain visible with the quantitative axis intentionally hidden.

Data inspection: 120 original area rows and all UTC date positions remain exact, Solar then Grid. All 322 box observations and independently calculated inclusive quartiles/min/max remain exact. Funnel order and values remain Viewed product 48,200; Added to cart 15,930; Started checkout 9,810; Entered payment 7,350; Purchased 6,120. Existing small-value tests still pin 0.001, 0.004 and zero; these integer gallery PNGs do not add fractional-stage visual coverage.

## Exact commands

Runner source: `.github/workflows/r3-integration.yml` at `9117b9272d4ef39782457778cd885da0e5e79da6` (GREEN); `2366786c13f25ce4a9dbddbda277514c30818d2c` (RED). It checks out the explicit product SHA and runs existing gallery machinery through the small `capture.py` adapter. No shared workflow was changed.

Environment: `MPLBACKEND=Agg`, `PYTHONUTF8=1`, `PYTHONPATH` unset, `DEEPVIZ_BROWSER_TESTS=1`, `DEEPVIZ_BROWSER_DEPS=$PWD`. Existing dependencies installed remotely with `python -m pip install -e '.[dev]'`, `python -m pip install 'playwright==1.65.2'`, `npm ci`, `npm run build`, `npm exec --no -- playwright install --with-deps chromium`, `python -m playwright install --with-deps chromium`.

```sh
python ../runner/pr161-integration/capture.py "$RUNNER_TEMP/r3-evidence/gallery" "$PWD"
python -m pytest -q python/deepviz/tests/test_v1_r3_final_pixels.py -p no:cacheprovider --basetemp="$RUNNER_TEMP/r3-evidence/regression-tmp" --junitxml="$RUNNER_TEMP/r3-evidence/regression.xml"
python -m pytest -q python/deepviz/tests/test_backend_antv.py python/deepviz/tests/test_v1_r3_g2_essentials.py python/deepviz/tests/test_v1_r3_release_blockers.py python/deepviz/tests/test_v1_r3_funnel_precision.py python/deepviz/tests/test_browser_acceptance.py -k 'not echarts' -p no:cacheprovider --basetemp="$RUNNER_TEMP/r3-evidence/affected-tmp" --junitxml="$RUNNER_TEMP/r3-evidence/affected.xml"
python -m ruff check python/deepviz/src/deepviz/engines.py python/deepviz/tests/test_v1_r3_final_pixels.py python/deepviz/tests/test_v1_r3_g2_essentials.py
python -m mypy python/deepviz/src/deepviz/engines.py
```

GREEN commands exit 0. RED regression exits 1; other RED commands exit 0. Initial diagnostic run [47718395269](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47718395269) had test-helper errors (missing forwarded browser version, wrong point origin and a callback lint error); those original logs are retained locally and were not accepted as valid browser RED evidence.

## Remaining independent gates

The old Q1 cohort at `b440b017e40664db19a7cf4c721b49170271a1fc` remains FAIL (13–15/20, title/layout zeros), with immutable images at `3fd8b726968ae152f39be771b7d7c889b5d657af`. This author assigns no replacement rubric score. LEAD must obtain an independent current-head reviewer report and Q1 sign-off, then authorize main integration and independent main checks. PR #161 stays draft. #112 SRI remains DASH-owned and separate.
