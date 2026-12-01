# R3-SOL-2 compact legend evidence

Product source: `8cf864335ba9d9535787e369aa4416f0648a2a7f` (PR #133), base main `89201b26d48fc1a8501d1068dfdc905b897929c4`.
Session: `ses_dcd8747e6ffeV3qxFOxqhZr6tO`. No independent review/visual sign-off is implied.

Command: R3 venv `python out/R3/harness/shoot.py --out out/R3/sol2/after-labels-width/antv --deps wt/R3-wave1 --engines antv --themes light,dark --sizes 900x520,240x320 --cases pie,sunburst`, then `sheets.py out/R3/sol2/after-labels-width antv`. Exact absolute Windows commands and source/readiness JSON are retained under out/R3/sol2. Browser-2 acquired with456MB, above400MB screenshot threshold; no browser suite was run under that exception. Both commands exit0. Eight pages ready; zero console/page/unexpected-request errors. G2 runtime5.4.8, SHA2567e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412.

Opened both sheets at full size. Pie: at240px Samsung is printed in full, separated from the Other marker; all six legend categories visible on both themes. Shares64.7%,18.6%,5.3%,6.2% fit without overlap; wide chart remains unchanged. Sunburst: at240px Data science is printed fully, separated from Security; all eight names visible. Analytics33.7% matches420/1248, Platform24.8% matches310/1248; no overlap in compact legends/shares. Wide Legal/title collision remains the known shell#120/D-016 dependency, unchanged by this compact allocation fix. Colors and raw source values unchanged. Scoped author readability/data-fidelity check is satisfactory for the compact legend change, not a whole-PR/independent visual PASS.

Root cause: G2 runtime/component.js horizontal-grid measurement excludes the column gap while GUI items.js subtracts it. Allocate the compact legend's actual available row width (`spec.width-32`, two native16px margins); keep native column gap. No fixture/assertion/tolerance/font-size relaxation.

Before/failure remains immutable at evidence commit `a77b043f6b137ba325414b98376698e548018707`, folder `pr-g2-labels/recovery-sol-not-pass/`. Historical original before/after folders also retained. The sibling `diagnostic-92e84fc` contains the zero-column-gap experiment: it painted complete names but markers touched text, NOT a visual acceptance image.

At capture: owned focused nonbrowser220passed962deselected3.15s, ruff/scoped mypy0. Full strengthened browser suite pending>=800MB resource gate and CI; no local browser PASS inferred from image generation. Reviewer/tester rows remain pending until independent reports exist.
