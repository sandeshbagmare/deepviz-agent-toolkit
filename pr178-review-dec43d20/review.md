What this change does: #178 makes G2's radar axis and polygon use the same horizontal inset at narrow widths. It spaces the radial ticks without changing the original names, category order, values or zero-based proportions.

**Specification: PASS. Quality review: APPROVE.** No must-fix or should-fix finding in the bounded #176 change at **dec43d20fa7b035330e6a5e40bfba68fd6efda31**, base **d95bd95b0ad5c668b9a72b94a37f4a766a45c167**. Reviewer **DASH / ses_dca34a103ffeaP7Bt01CxrSMh3**, not an author of this R3 change. Independent fresh execution: **32 passed, zero failures/errors/skips/xfails**. This source review is not the separate Q1 rubric sign-off or delivery to main.

## Scope and correctness

Read the complete review brief/package, author report, original #176 brief, live issue, current AGENTS.md, D-001, release rubric, full diff and connected `_antv`/native routing/browser/probe/test code. The product delta is confined to `_antv` radar at `python/deepviz/src/deepviz/engines.py:1410`: root-cause comment, shared bounded left/right inset and narrow radial `tickCount=3,titleSpacing=4`. No new dependency, runtime option surface, contract, shell/theme or other-engine change. Existing chart generation is proportional to the input record count; the new maximum-label scan replaces the same existing scan, so it adds no new scaling concern.

Git-byte comparison proves everything outside `_antv` is identical to main, including the HTML shell. Whole-file AST comparison of the existing essentials test excluding only the claimed parametrization is identical to base: original fixtures/body/assertions remain. Shared `test_browser_acceptance.py` and `v1_r3_g2_probe.cjs` bytes are unchanged. New observer lives in the new 141-line R3 test. Product diff is 3 files, 145 additions/4 deletions; whitespace check exit 0 and main ancestry verified. No ownership violation found.

Pinned G2 5.4.8 source confirms the mechanism. `component-axis.js.txt:174` derives arc radius from its component box; coordinate outerRadius changes grid length, not that radius. `runtime-layout.js.txt:340` subtracts both horizontal insets from the center section used for component placement. This fixes the axis and polygon together. The condition and label estimate are retained; wide-path PNGs and scenes remain unchanged. The inset cap cannot exceed half the adapter's available-width estimate. The narrow tick change preserves scale domain `[0,100]`; it changes tick density, not the data/zero baseline.

The six original values/order are Speed82, Reliability91, Comfort64, Safety88, Efficiency73, Price55, followed by Speed82 only to close the polygon. All four actual native payloads are finite JSON and preserve those values/order; no fallback/truncation/placeholder. Scene x domains retain this order. Measured radius ratios match score/max(score), maximum error below 1e-9, versus the unchanged .03 tolerance. Strict in-canvas and pairwise non-overlap checks on both scene rectangles and measured painted ink also pass independently, without even using the existing 1px boundary slack.

## Actual before/after and observer checks

Preserved author original artifacts were inspected **in place**, with no download or overwrite. Original baseline JUnit: unchanged narrow `--runxfail` **1 failed**, new controls **2 failed/2 passed**, zero skips/errors. Shared-inset candidate: unchanged narrow body **1 passed before xfail removal**. New tick regression then records **2 failed/6 passed** at 240px in both themes before tick spacing. Final original JUnit: **8+24 pass**, zero other outcomes. These actual REDs and intermediate observations remain in `verification.json`; they are not relabeled as fresh executions.

Opened **all eight final originals** (four chart PNGs plus four full-page PNGs), and **all eight baseline originals** (same four controls, both chart/page), 16 files total. No contact sheet, resizing or annotation was used. Full exact local paths, hashes and individual notes are in `review-pr178-evidence/image-observations.json`. Final original chart/page dimensions are 240×320/280×900 and 900×520/940×900.

Final prefix:
`C:/Users/bagma/dv-v1/out/LEAD/release-dispatch-20261206/r3-176-final-47732569216/r3-176-dec43d20fa7b035330e6a5e40bfba68fd6efda31-1/layout-tmp/r3-radar-layout0/`

Before prefix:
`C:/Users/bagma/dv-v1/out/LEAD/release-dispatch-20261206/r3-176-red-47729035939/r3-176-a04608690d0e3a575029bddf274911d99aa2b1a1-1/layout-tmp/r3-radar-layout0/`

Each table folder contains both opened `chart.png` and `browser.png` originals:

| Control | Final suffix | Before suffix | Observed |
| --- | --- | --- | --- |
| light240 | radar-light-240/deepviz-hr2j30cb/ | radar-light-240/deepviz-jittfcd_/ | Before loses the start of Efficiency and end of Reliability; numbers crowd. Final names complete/horizontal, 0/50/100 and score separate. Price and100 are close but ink boxes do not touch. Compact polygon leaves vertical space. Page has one title, collapsed data and one wrapped network note. |
| dark240 | radar-dark-240/deepviz-f3kh1ibp/ | radar-dark-240/deepviz-agy1k888/ | Same before clipping/crowding; final full names/ticks visible, blue polygon distinct on dark surface. Page retains one title/collapsed data/disclosure. |
| light900 | radar-light-900/deepviz-j5wx1d36/ | radar-light-900/deepviz-76ni8s_1/ | Before/final chart AND full-page PNGs byte-identical. Full names, large polygon, regular0/20/40/60/80/100 and score. Pale grid is subdued. |
| dark900 | radar-dark-900/deepviz-pjqm_jnj/ | radar-dark-900/deepviz-lcf2xfss/ | Before/final chart AND full-page PNGs byte-identical. Polygon, labels and numbers legible; subdued dashed grid, one page title. |

Read actual `_PAINT`/`_SCENE` observer: transformed `measureText().actualBoundingBox*` corners record real ink, `globalAlpha` and fill at the canvas call, while scene boxes are checked separately. The original text/geometry assertions were not weakened. All new actual scenes and eight PNGs exactly match the independent fresh run byte-for-byte, not merely file existence. Actual category ink extends x17.865–223.352 at240 and179.365–721.852 at900, fully inside. Category/numeric alpha is **1**; score-title alpha is **0.9**, so it is not reported as opaque. Alpha-composited minimum text contrast is **10.768:1 light /12.492:1 dark**, above4.5. Readiness fulfills and recorded page/console/unexpected/failed request/render errors are empty; only the exact pinned runtime is requested. A readiness pass alone was not used as image approval.

## Fresh independent execution

One bounded public job: [47741828321](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47741828321), SUCCESS, workflow wall83s, never-merged own evidence/dash runner **38776b9124f1521a5634c2389f3fc1c89edaaa8b**. Reused existing `dash-visual-layout.yml`; only source/selected cohort, same-process provenance guards, explicit Node/browser setup and artifact identity were adapted. No shared product workflow/framework, full matrix, gallery or scale dispatch. The run was already complete when discovered, so **no watcher was started**; one background artifact collector finished0. No duplicate job or retry.

Remote setup exits0: `npm ci`, `npm run build`, editable `.[dev,columnar]` plus Python `playwright==1.65.2`, Python and locked npm Playwright Chromium installation. This reuses the runner's pre-existing columnar extra; no columnar tests added. Python3.12.16, pytest9.2.0, Pydantic2.14.4, Node24.22.3, npm Playwright1.65.1/PythonPlaywright1.65.2, Chromium159.0.8154.6. G2 **5.4.8**, runtime SHA-256 **7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412**. Installed G2 axis/layout source exactly equals the preserved author vendor sources.

Actual argument-equivalent pytest CLI, invoked by `pytest.main` in the **same PID3178** as module-import/pre/post Git-byte checks (not a second execution):

```text
python -m pytest -q --strict-markers -p no:cacheprovider --basetemp=/home/runner/work/_temp/pr178-independent-47741828321/pytest-tmp --junitxml=/home/runner/work/_temp/pr178-independent-47741828321/focused.xml python/deepviz/tests/test_v1_r3_radar_layout.py python/deepviz/tests/test_backend_antv.py python/deepviz/tests/test_v1_r3_g2_essentials.py
```

**Exit0;32 passed/zero failures/errors/skips/xfails**:8new+12backend+12essentials,32unique identities exactly equal to the author's final8+24 union. Includes both old radar parameters, with the exact unchanged radar-narrow body. JUnit suite **6.377s**; measured `pytest.main` wall **6.760s**. `PYTHONPATH` unset, `MPLBACKEND=Agg`, `PYTHONUTF8=1`, browser enabled/localdeps, unique basetemp/no pytest cache. All nine product source modules and six test/probe files match pinned Git bytes before and after; five actual editable imports resolve inside the pinned checkout. Engine/import hash **72ed3ff57bd8ded942014b9e29e0530abaa221d23712178cefe76d02c7fdf903**; HEAD/tracked files unchanged. Full argv, identities, versions, source/test/import paths/hashes/PID and elapsed time are in original `independent-rerun/provenance.json` and XML.

Only the **new independent original ZIP** was downloaded once: artifact **16026581155**,1,203,819bytes, SHA-256 **c8f396aa06987ba1a1d384b236448e8c7fba02d0eb2e77e38e9e11fac637859e**, matching GitHub metadata. Archive paths validated before extraction. Original ZIP/log/XML/provenance and exact collection argv/start/exits/duration remain in `review-pr178-evidence/` and `commands.jsonl`. Local `inspect-review.py` exits0 using stdlib/Git only. An initial inspection assertion incorrectly assumed score-title alpha1; actual paint showed0.9, so the inspection now verifies that real value and computes its composited contrast. No product/test change or rerun followed this inspection correction.

## Existing automatic CI and limits

Read existing receipts/XML/logs under `r3-176-pr178-ci/`, no redownload. Python47735913630/npm47735913667: all12checks SUCCESS atdec43d20. Independently parsed all four original source stamps and full-suite XMLs: each **4,825passed/54skipped/0failures/errors/xfails**, with both original radar parameters actually passing. Eight new observer cases skip in normal opt-in-disabled jobs and execute with zero skips in the new independent run above. Remaining ordinary skips are retained, not passes/waivers. Existing lint/types/schema/distribution steps succeed; not independently rerun because this task requests the focused32 execution only.

**Not checked:** separate Q1 all-four rubric scoring/sign-off, live CDN/SRI, Windows/browser diversity, arbitrary longer/category sets, negative/zero-only radar data, old unrelated51-case pixel suite, full gallery/scale/build matrix beyond read-only normal receipts, merge/delivery to actual main. The bounded spec concerns the original six scores/identities at240/900 in both themes; no claim of universal text fitting. Q1 remains necessary for visual rubric/readability judgement, including compact narrow layout. #177/#175 Vega work is separate and not a dependency of this review.

Local RAM at08:36:34+05:30 was766,364KiB, below1.5GiB. Local product imports/tests/render/build/browser/install/lint/type **not run**. Only source/Git/stdlib/artifact/image inspection. Own #165 branch/report untouched atb7d7f6b; R3 source/test/PR body untouched. No child, main/author push, merge, issue closure, settings/auth change, deletion or release. Only own evidence/dash was pushed. This review's one UTF-8 PR comment is explicitly authorized by LEAD; publication/readback recorded below.

Verdict: APPROVE for this bounded source/test review. Q1 and eventual exact-main independent verification remain mandatory.
