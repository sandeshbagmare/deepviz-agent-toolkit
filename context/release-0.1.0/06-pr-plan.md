# PR creation and consolidation plan

- Default branch: `main`
- Main SHA reconciled: `2c0121e63ad9e8dfd7c9898358489b4a42625e5c`
- Date: 2026-11-29
- Plan version: 1.1 (Wave1 product accepted; this private status checkpoint requires fresh gates)

Current checkpoint (2026-11-29): Wave1 PRODUCT EXIT verified-on-main `2c0121e63ad9e8dfd7c9898358489b4a42625e5c` by root decision492bfc23. Only boundednormalization and narrowSharedChartSpec Y; Arrow/streaming/futureN. STATUS-CHECKPOINT-02 is satisfied by PR51/main8c9 (CI run 46236723722; non-author QA 67/67); PR52/main31c is the current context base. Wave2 product candidates still require their own exact-head gates; wave1tag notcreated/G1-G4pending.

Historical 20eb/PR49 source capture (2026-11-28; superseded by the current 2026-11-29 checkpoint, retained verbatim below):

HELD STATUS-CHECKPOINT-01 private true-rebased copy on main20eb; old b5 status ref remainsc597. PR48 NEW01component mainQA accepted20eb; initial398/9/0/helper history preserved, combinedrowsN/NEW02construction notdispatched. Ordinary1000 cap/private hold and freshcheckpoint2+2/publication/CI/INT/mainQA gates apply; this checkpoint does not advance product work. User forbids main-to-feature merges, force-push/history rewrite and branch deletion. fix_norm authored the published65b normalization replacement, now merged20eb with its source branch preserved; old #40 is unaccepted/nonpromotable. Published #41-46 remain preserved preparation/source records; after dependency main QA, use fresh unpublished true-rebase/scoped-selection branches, publish once, and map full keeper paths/SHAs before superseding old PRs. All tests/exact2+2/CI/main-QA gates remain.

## Existing PR actions

| PR | Disposition | Planned action |
|---:|---|---|
| #33 | V1-MERGE | Already merged; leave unchanged. |
| #38 | V1-MERGE | Already merged; leave unchanged. |
| #39 | MERGED baseline | Merged at `54dd12e2d8d5d69e25426e92c313f0f79e00de81`; leave its branch/checkout unchanged. QA-01 result-main baseline verification passed; full release remains unverified. |
| #31 | CLOSE-SUPERSEDED (conditional) | Live state: open draft, stale base `0ae2cf26426822135fc10d337fcacf580b7ed833`, head `62344d85f5f471767b7aa3a2005a9e000ca06440`, 324 paths and +36,025/-3; Python 3.11-3.13 jobs fail. Preserve useful focused work before any superseding disposition; do not rebase/merge its broad diff. |

RM-01 approves focused size exceptions for this coherent plan amendment (approximately 1,100 metadata/documentation changed lines) and NEW-01 (at most 2,750 changed lines across exactly the 10 claimed paths). PR #40 at `a94f85c47e9a18f01009484a6813738eb8259a03` against `main@f692014b9c7eb6a9fe0aa6f27b76b40426f053a7` measures 2,687 additions + 2 deletions = 2,689 changed lines. The 61-line tolerance is only for necessary review/rebase fixes and regenerated normalization evidence within this existing coherent task; additional paths or unrelated scope require a new plan-change ruling. Do not split arbitrarily or omit tests to reach a line count. Two independent exact-head reviewer reports, two tester reports, current-main rebase/checks, dependency order and sequential merge gates remain unchanged. NEW-02 has a separate RM-approved 1,300-line ceiling across its five audited regression/harness/test paths plus scale-output JSON/PNG only; the remaining 96 lines are solely for compact actual evidence and necessary fixes within those seven paths. All required tests remain mandatory.

## Preparation and promotion

User policy is binding: no main-to-feature merge commits, no force-push/history rewrite, and no branch deletion. Preserve published #40-46 branches as preparation/source records. After each prerequisite is merged and verified on main, build a fresh UNPUBLISHED current-main branch by true rebase of a private copy or scoped product selection, with zero feature merge commits; publish it once, open only the necessary replacement PR, and map every retained/excluded path and source/keeper SHA before RM may supersede the old PR. No quota/duplicate tickets or PRs, no old-draft promotion, no dropped tests; all fresh exact-head 2+2/CI/dependency and non-author main-QA gates remain.

## New PRs

Every PR requires two independent reviewer reports and two independent tester reports on the exact head. Each report records identity, scope, exact commit, findings, commands, results and limitations. Commit screenshot/SVG/PNG evidence and embed its repository path in the PR body, including for plan-only or non-rendering work; use an artifact derived from the actual tested input/output or release-plan state. New commits/rebases invalidate prior reports and evidence.

### PLAN-CHANGE-01 - merged baseline (#39)

Merged at `54dd12e2d8d5d69e25426e92c313f0f79e00de81`. The following original PR template is historical; the current renderer-split amendment is separate and local only. QA-01 result-main baseline verification passed; full release remains unverified.

Create a plan-only PR from `plan/release-0.1.0-owner-decisions` against current `main`; keep the diff inside `context/release-0.1.0/`. It synchronizes canonical YAML with Markdown, adds Arrow/Parquet test ownership, records the caller's #28 revision, maps all 11 live P0s to their wave or deferral, and embeds the committed release-wave SVG. Require two exact-head reviewer reports, two exact-head tester reports, and successful `git diff --check`, YAML/JSON parse, cross-file scope checks and SVG XML validation. Merge before opening NEW-01.

The PR body must include the exact head SHA, test output, all four report summaries/links, and:

```markdown
## Visual evidence
![DeepViz 0.1.0 release plan](context/release-0.1.0/evidence/plan-change-wave-map.svg)

Current visual qualification (2026-11-29): the existing SVG now depicts accepted product main2c,557source/555columnar/base480+75Arrowabsence/14manualE2E and Wave1 PRODUCT VERIFIED. Arrow-enabledCI/renderer-scale/futureN, G1-G4 and checkpoint gates remain pending. Canonical `current_delivery_checkpoint.visual_evidence` binds summarySHA256 `e07cb551a0c3f43f70d1e83acd934290067d7f6fedb12becc7bd379bb2d063d7` and exactSVG SHA256 `234f8394a0b776b7602afeb2672c58fa35baf5918341cba0b1a7911eae353899`. Historical b5-state image: https://github.com/sandeshbagmare/deepviz-agent-toolkit/blob/506f35d2ba72ac264816daa28f71bd535bc8f36a/context/release-0.1.0/evidence/plan-change-wave-map.svg (SHA256 `3862f9978c9f0001e5cd10b36be963438f6cfcea1c4a987520ced14bc14dc2a0`, dated2026-11-28); it is history, not the current image.
```

### NEW-01 - [v1][W1][feature] add bounded Python input normalization

- Action: prepare `release/v1/w1-python-normalization` in an isolated branch; promote to a PR only in Wave 1 after the approved dependencies. Select the latest96 normalizer provenance with the focused PR #40 fixes, necessary input/GraphQL/Arrow tests, minimal public package exports, selector model/schema contract, existing normalization smoke harness and measured JSON/SVG evidence in the 10 claimed paths. Earlier refs are provenance/test sources, not a replay list.
- Source branches: `feat/ingestion`, `feat/r34-python-data-foundation`, `test/graphql-contract`, `agents/r10-04-utf8-field-envelope`, `test/n19-formats`, `agents/r45-04-private-numeric-accounting`.
- Source selection: RM ruling: use latest96 normalizer provenance (R17/exact finite sum/mean/owned-input and R45 fixes), necessary input/GraphQL/Arrow tests, minimal __init__.py exports, and the focused reviewed PR #40 follow-ups. NEW-01 also owns selector-boundary changes in `python/deepviz/src/deepviz/models.py` and `schemas/chart-spec.schema.json`, its existing `scripts/benchmark_scale.py` smoke harness, and measured `docs/verification/normalization/normalization-output.json` plus `docs/verification/normalization/normalization-output.svg`. These five paths are part of the same bounded-normalization task, not permission for broad schema/package/docs work. Do not replay old patches or whole 9ce04fc/355637c commits; exclude TypeScript, coordination and unrelated evidence dumps.
- Source commit references: `a711ea5c9f4b97d53a80e1cac86c42e25c9d4dbc`, `9531dab2b4d629c6fffdff9b7dc7dfcebb3def03`, `6c412e0f6be7e96a24a7f6c5cbcfdba9a48ef2c5`, `429890b45bb1e85087507e07b95dcd382aa53ab4`, `0ea34db2217037c309ab5ce77361b9e2c3dadd50`, `96b819aee5b01ba88b5a609b587331a528aaa070`.
- Files: `python/deepviz/src/deepviz/normalize.py`, `python/deepviz/tests/test_normalize.py`, `python/deepviz/tests/test_graphql_contract.py`, `python/deepviz/tests/test_n19_formats.py`, `python/deepviz/src/deepviz/__init__.py`, `python/deepviz/src/deepviz/models.py`, `schemas/chart-spec.schema.json`, `scripts/benchmark_scale.py`, `docs/verification/normalization/normalization-output.json`, `docs/verification/normalization/normalization-output.svg`.
- Size: RM-approved coherent size exception: at most 2,750 changed lines across the 10 claimed paths; PR #40 at `a94f85c47e9a18f01009484a6813738eb8259a03` measures 2,687 additions + 2 deletions = 2,689 changed lines. The 61-line tolerance covers only necessary review/rebase fixes and regenerated normalization evidence within this existing task; additional paths or unrelated scope require a new ruling. Retain exact-head 2 reviewer + 2 tester gates.
- Labels: `v1`, `wave-1`, `type:feature`, `P1`, `planned`; update lifecycle label. Rebase and rerun checks before review.
- Merge: squash; Revert squash, rerun main suite, stop wave.

```markdown
## What
[v1][W1][feature] add bounded Python input normalization.
## Why (links: issue #, plan item)
Owner-confirmed Python-only 0.1.0; issues #5, #6, #7, #8; plan NEW-01.
## Source branches consolidated
feat/ingestion, feat/r34-python-data-foundation, test/graphql-contract, agents/r10-04-utf8-field-envelope, test/n19-formats, agents/r45-04-private-numeric-accounting
## Depends on (PRs that must merge first)
PLAN-CHANGE-02 merged FIRST, then true rebase of this unpublished branch onto resulting main before one publication; fresh exact-head checks/2+2/CI and exact-main QA mandatory.
## Files touched
python/deepviz/src/deepviz/normalize.py, python/deepviz/tests/test_normalize.py, python/deepviz/tests/test_graphql_contract.py, python/deepviz/tests/test_n19_formats.py, python/deepviz/src/deepviz/__init__.py, python/deepviz/src/deepviz/models.py, schemas/chart-spec.schema.json, scripts/benchmark_scale.py, docs/verification/normalization/normalization-output.json, docs/verification/normalization/normalization-output.svg
## How tested (commands + results)
Normalization, GraphQL, Arrow Table/RecordBatch/Reader, IPC file/stream, Parquet path/buffer, malformed/duplicate/oversized nested input, optional-extra error; install [columnar], verify zero skips, full pytest/Ruff/mypy. Verify selector model/runtime/checked-in-schema parity and no-read/no-open controls; run the existing benchmark smoke and validate the measured JSON/SVG evidence. Correct both existing JSON/SVG artifact provenance records to the actual final tested source, and add/retest the newly found shared-_connection-DAG scan, empty-DAG _flatten scan, and ArrowUnion preconversion-amplification regressions in existing normalize.py/test_normalize.py paths. No main-to-feature merge, force-push, omitted test or extra path is authorized; recount against the existing NEW-01 ceiling. The fifth Arrow-schema-DAG work-budget regression must remain covered in the final-main rerun within existing claimed paths; preserve all29 new regressions and every prior case. Old40/7296 gates invalid; plan2 FIRST, then true-rebase/rerun/recount on resulting main before one publication.

## Risk & rollback
RM ruling: use latest96 normalizer provenance (R17/exact finite sum/mean/owned-input and R45 fixes), necessary input/GraphQL/Arrow tests, minimal __init__.py exports, and the focused reviewed PR #40 follow-ups. NEW-01 also owns selector-boundary changes in `python/deepviz/src/deepviz/models.py` and `schemas/chart-spec.schema.json`, its existing `scripts/benchmark_scale.py` smoke harness, and measured `docs/verification/normalization/normalization-output.json` plus `docs/verification/normalization/normalization-output.svg`. These five paths are part of the same bounded-normalization task, not permission for broad schema/package/docs work. Do not replay old patches or whole 9ce04fc/355637c commits; exclude TypeScript, coordination and unrelated evidence dumps. Rollback: Revert squash, rerun main suite, stop wave.
## Visual evidence (committed repository paths; embed every image)
![Measured normalization output](docs/verification/normalization/normalization-output.svg)
Machine-readable companion: `docs/verification/normalization/normalization-output.json`.
## Checklist
- [ ] Rebased on latest main
- [ ] Two independent reviewer and two tester reports on exact head
- [ ] CI green
- [ ] Tests added/updated
- [ ] No unrelated changes
- [ ] Docs updated if behaviour changed
```


### NEW-02 - [v1][W1][test] verify bounded reducer regressions and streaming scale

- Action: preserve published preparation/source `release/v1/w1-python-scale` unchanged. Only after dependency main QA, prepare a fresh UNPUBLISHED true-rebased/scoped-selection current-main replacement (branch/PR TBD), publish once, and map all keeper paths/SHAs before superseding old; never force-push or merge main into the feature.
- Source branches: `feat/r34-python-data-foundation`, `fix/r17-normalizer-boundaries`, `agents/r10-16-finite-overflow-fix`, `agents/r45-04-private-numeric-accounting`.
- Source selection: RM ruling: NEW-01 selects latest96 normalizer with reviewed reducer correctness fixes. NEW-02 does not replay those hunks; add reducer regression/scale acceptance and only newly demonstrated necessary fixes. Historical ec9f669 -> 5ba8603 order is provenance, not replay sequence.
- Source commit references: `ec9f669eff28cd5351da142765b7755e3b2f484f`, `5ba860305dcc86ac2f95f01705b984d2b40f2799`, `c1b0b29a84c3f6cb69c6be9cc73cf0330043cf19`, `a7363be273d7b3bbcb1b52ef79a58bb4e6d0e3be`, `7ab546251029df169604358448ecd462d8db5e6f`, `546c25ea75ee9d8a41b3832aa639664bc9a683b5`, `96b819aee5b01ba88b5a609b587331a528aaa070`.
- Files: `python/deepviz/tests/test_r07_finite_overflow.py`, `python/deepviz/tests/test_r17_normalizer_boundaries.py`, `python/deepviz/tests/test_r45_numeric_state_accounting.py`, `scripts/verify_python_scale.py`, `tests/test_release_scale.py`, `docs/verification/scale/scale-output.json`, `docs/verification/scale/scale-output.png`.
- Size: <=1,300 changed lines across these seven paths only; audited+1,204/-0 leaves96 for compact actual evidence/necessary fixes in those paths. No omitted tests; fresh exact-head2+2/CI/dependencies/main-QA unchanged.
- Labels: `v1`, `wave-1`, `type:test`, `P1`, `planned`; update lifecycle label. Rebase and rerun checks before review.
- Merge: squash; Revert this squash only; keep NEW-01.

```markdown
## What
[v1][W1][test] verify bounded reducer regressions and streaming scale.
## Why (links: issue #, plan item)
Owner-confirmed Python-only 0.1.0; issues #8, #22; plan NEW-02.
## Source branches consolidated
feat/r34-python-data-foundation, fix/r17-normalizer-boundaries, agents/r10-16-finite-overflow-fix, agents/r45-04-private-numeric-accounting
## Depends on (PRs that must merge first)
NEW-01 merged; isolated preparation may run in parallel, with rebase and exact-head checks afterward.
## Files touched
python/deepviz/tests/test_r07_finite_overflow.py, python/deepviz/tests/test_r17_normalizer_boundaries.py, python/deepviz/tests/test_r45_numeric_state_accounting.py, scripts/verify_python_scale.py, tests/test_release_scale.py, docs/verification/scale/scale-output.json, docs/verification/scale/scale-output.png
## How tested (commands + results)
Exact finite SUM/MEAN and transient-overflow controls; R07/R17/R45 numeric-state/owned-input tests; bounded Arrow streams; scripts/verify_python_scale.py and tests/test_release_scale.py at 10/1K/100K/1M/10M. Machine-readable normalizer evidence now; renderer-linked scale and independent replication before #22 closure. Do not reapply fixes already in NEW-01. Record final exact base/head, full numstat and actual evidence; no template or old-head check is a pass.

## Risk & rollback
RM ruling: NEW-01 selects latest96 normalizer with reviewed reducer correctness fixes. NEW-02 does not replay those hunks; add reducer regression/scale acceptance and only newly demonstrated necessary fixes. Historical ec9f669 -> 5ba8603 order is provenance, not replay sequence. Rollback: Revert this squash only; keep NEW-01.
## Visual evidence (committed repository paths; embed every image)
![Actual tested output](path/to/committed-artifact.svg)
## Checklist
- [ ] Rebased on latest main
- [ ] Two independent reviewer and two tester reports on exact head
- [ ] CI green
- [ ] Tests added/updated
- [ ] No unrelated changes
- [ ] Docs updated if behaviour changed
```


RM exception: Audited PR #41@49431aced25f21f4543d00853623c7d2b5b23fc8: +1,204/-0 across five existing regression/harness/test paths. RM-01 authorizes a NEW-02-only ceiling of 1,300 changed lines across those five paths plus docs/verification/scale/scale-output.json and scale-output.png only. The remaining 96 lines cover compact measured evidence and necessary fixes within those seven paths only; do not drop tests. Actual final-head recount remains required.

### NEW-03 roll-up / existing PR #42 preservation

Split proposal only: `NEW-02 -> NEW-03A -> NEW-03B -> NEW-04`; NEW-03 is not a standalone replacement PR and closes only after both child merges are independently verified on main. Preserve PR #42 at its captured baseline source head `79bbb12a396d6d138c1ac54ea93b827aba5bb923` until all retained/excluded hunks and evidence are mapped to keeper PRs. No GitHub action is requested or claimed.

### NEW-03A - [v1][W2][feature] add shared render boundary, Matplotlib and Vega-Lite

- Local draft only: no replacement GitHub PR opened. Planned branch `release/v1/w2-python-renderers-static` must be prepared on a fresh UNPUBLISHED true-rebased/scoped-selection current-main branch after dependency main QA; the published preparation branch is preserved.
- Source branches: feat/renderers, test/backend-vega. Ordered source references: `31acb2f6e58bc83f71c1736af9d4be37c56ad59c`, `420a956788c9b78529d3348650a32913090f5671`. Apply mixed commits with `--no-commit` and stage only scoped hunks; do not replay broad renderer ancestry.
- Historical pre-amendment size: Earlier <=982 projection is historical. Prepared fdb7718050b9065ffcc6c770662268f392603980 measures 975 changed text lines plus three PNGs against its f692014 merge-base. Prepared only, not on main or final dependency base; retain all tests and actual <=1,000 final-head cap/recount after true rebase.
- Historical conditional amendment `NEW-03A-REPAIR-01`: <=1,100/12 paths, with <=100 incremental repair/regression lines, only for the original single-candidate proposal. Its context prerequisite is satisfied at PR52/main31c; the frozen product capture remains CHANGES_REQUIRED. The current repair uses the superseding C/R/S route: C context-only, then R with exactly `_replay.py` and `test_replay.py`, then S with the existing 12 renderer paths. R and S each use an ordinary <=1,000 cap. The old exception, earlier product GO, and original path list do not authorize new R/S source work.
- Evidence gates: each child requires its own exact-head two independent reviewer and two independent tester reports, observed green CI and non-author QA after merge. Every required test remains mandatory; the historical 1,100-line estimate is not a pass for the current R/S candidates, whose ordinary <=1,000-line caps require actual recounts.
- Merge: squash. Preserve PR #42 until replacement coverage is fully accounted for; do not close or rewrite it through this draft.

```markdown
## What
[v1][W2][feature] add shared render boundary, Matplotlib and Vega-Lite; logical parent NEW-03 is complete only after NEW-03A and NEW-03B are both verified-on-main.
## Why (links: issue #, plan item)
Python-only 0.1.0; issues #9 and #11; plan item NEW-03A. Renderer source scope remains unchanged.
## Source branches consolidated
feat/renderers, test/backend-vega
## Depends on (PRs that must merge first)
Current S candidate requires accepted C context amendment and R replay dependency verified on actual main; use that exact accepted R main as its base. R requires accepted C main and its own fresh product GO.
## Files touched
The exact 12 product paths in `19-new03a-repair-plan-change.md`: four existing code/test paths, seven existing evidence paths and the already locally authorized one-line existing-workflow pip compatibility edit. No context path enters this product PR.
## How tested (commands + results)
Run complete relevant tests in test_render.py and test_static_browser.py with real Matplotlib PNG/SVG and Vega-Lite SVG/HTML/fallback artifacts; inspect bar/table/dashboard semantics, titles/labels, MIME/manifest, safe text/paths and browser console/runtime/network behavior. Keep all required tests; no skipped required case. Run full Python regression, Ruff, mypy and applicable package/build checks; observed green CI and two independent reviewer plus two independent tester reports must target exact final head. Rebase onto exact post-NEW-02 main before final reports; non-author QA verifies the merge on exact main. Record actual commands/results, exact base/head and the complete numstat; no execution pass is claimed by this template.
## Risk & rollback
Shared engines.py/render.py/test_render.py paths are serialized: NEW-02 -> NEW-03A -> NEW-03B -> NEW-04. Stage only the shared render/artifact boundary plus Matplotlib and Vega-Lite hunks; exclude Plotly/ECharts/AntV implementation. Rollback: Revert NEW-03A squash if required, rerun main checks and stop the dependent renderer queue; preserve normalized main.
## Visual evidence (committed repository paths; embed every image)
Commit compact actual gallery output under `evidence/new03a/**` and embed each final image path here. This template is not visual evidence.
## Checklist
- [ ] Current C context amendment and R replay dependency accepted sequentially with non-author exact-main QA; fresh S product GO
- [ ] Actual S diff <=1,000 changed text lines/12 exact paths against accepted R main; three PNGs separate; no required tests omitted
- [ ] Rebased on exact dependency main and CI green
- [ ] Two independent reviewer and two independent tester reports target exact final head
- [ ] Actual output gallery committed and embedded
- [ ] Non-author exact-main QA recorded after merge
```

### NEW-03B - [v1][W2][feature] add Python Plotly renderer

- Local draft only: no replacement GitHub PR opened. Planned branch `release/v1/w2-python-renderers-plotly` must be prepared on a fresh UNPUBLISHED true-rebased/scoped-selection current-main branch after dependency main QA; the published preparation branch is preserved.
- Source branches: feat/renderers, test/backend-plotly. Ordered source references: `31acb2f6e58bc83f71c1736af9d4be37c56ad59c`, `420a956788c9b78529d3348650a32913090f5671`. Apply mixed commits with `--no-commit` and stage only scoped hunks; do not replay broad renderer ancestry.
- Size: Planning estimate only: approximately 239 changed lines; not a measured diff. Actual full proposed diff must be <=1,000 changed lines including every required test and text evidence file.
- Evidence gates: each child requires its own exact-head two independent reviewer and two independent tester reports, observed green CI and non-author QA after merge. Every required test remains mandatory; an estimate does not pass the actual <=1,000-line gate.
- Merge: squash. Preserve PR #42 until replacement coverage is fully accounted for; do not close or rewrite it through this draft.

```markdown
## What
[v1][W2][feature] add Python Plotly renderer; logical parent NEW-03 is complete only after NEW-03A and NEW-03B are both verified-on-main.
## Why (links: issue #, plan item)
Python-only 0.1.0; issue #10; plan item NEW-03B. Renderer source scope remains unchanged.
## Source branches consolidated
feat/renderers, test/backend-plotly
## Depends on (PRs that must merge first)
NEW-03A merged and verified on exact main; this renderer-split plan-change approved and merged.
## Files touched
python/deepviz/src/deepviz/engines.py, python/deepviz/src/deepviz/render.py, python/deepviz/tests/test_render.py, python/deepviz/tests/test_plotly_browser.py, evidence/new03b/**
## How tested (commands + results)
Run Plotly-scoped test_render.py and test_plotly_browser.py cases with actual HTML and browser output, including hostile titles/labels, literal text, trace/axis semantics, artifact/MIME/manifest and browser console/runtime/network behavior. Rerun Matplotlib/Vega-Lite regression controls from NEW-03A. Keep all required tests; no skipped required case. Run full Python regression, Ruff, mypy and applicable package/build checks; observed green CI and two independent reviewer plus two independent tester reports must target exact final head. Non-author QA verifies the merge on exact main. Record actual commands/results, exact base/head and the complete numstat; no execution pass is claimed by this template.
## Risk & rollback
Rebase onto the actual NEW-03A main merge, preserve the shared render boundary and static backends, and stage Plotly-only implementation/test hunks. No broad source commit or TypeScript replay. Rollback: Revert only NEW-03B squash; preserve NEW-03A shared boundary, Matplotlib and Vega-Lite, rerun static regression/main checks and stop NEW-04 promotion. After revert, mark NEW-03B and the NEW-03 roll-up unverified until the affected exact-main QA passes again.
## Visual evidence (committed repository paths; embed every image)
Commit compact actual gallery output under `evidence/new03b/**` and embed each final image path here. This template is not visual evidence.
## Checklist
- [ ] Actual full diff <=1,000 changed lines; no required tests omitted
- [ ] Rebased on exact dependency main and CI green
- [ ] Two independent reviewer and two independent tester reports target exact final head
- [ ] Actual output gallery committed and embedded
- [ ] Non-author exact-main QA recorded after merge
```

### NEW-04 - [v1][W2][feature] add Python ECharts and AntV G2 renderers

- Preserve published preparation/source `release/v1/w2-python-renderers-b` unchanged. After dependency main QA, prepare a fresh UNPUBLISHED true-rebased/scoped-selection current-main replacement branch/PR TBD, then one publication and full keeper mapping; no old-draft promotion.
- Source branches: feat/renderers, fix/r20-antv-color-scale, fix/r23-count-channel, fix/r45-17-antv-subnormal, agents/r10-03-echarts-numeric-x, agents/r38-18-antv-source-review, review/r35-12-count-source. Ordered source references: `31acb2f6e58bc83f71c1736af9d4be37c56ad59c`, `420a956788c9b78529d3348650a32913090f5671`, `3185e0d9936c7d6f1a9d30b94089b804d75fe991`, `4429f0521612b97eee3790f0d8d0fbc3cad3f8be`, `85796dbe3360fb88686f2e7188122e2da80d54c2`. Apply mixed commits with `--no-commit` and stage only scoped hunks; do not replay broad renderer ancestry.
- Size: Prepared overlay4f59c12ad2fb5a976ca6759477d1483eea597431 versus dependency14539a280ab1cb91f93b2c06f9105cd646f7c2a3 measures+964/-14=978 changed text lines across15 paths, with8 PNGs. Neither overlay nor dependency is main acceptance; fresh unpublished replacement/current-main rebase and final<=1000 recount remain mandatory. Independent23-browser/34-unit receipt is for real product commit9cc5c9e802064d18f253e39795c832128c84afbe; author receipt stored at4f59 separately reports462 pytest/23 browser. Neither is final replacement-head or main acceptance.
- Evidence gates: each proposed slice requires its own exact-head two independent reviewer and two independent tester reports, observed green CI and non-author QA after merge. Every required test remains mandatory; an estimate does not pass the actual <=1,000-line gate.
- Merge: squash. Preserve PR #42 until replacement coverage is fully accounted for; do not close or rewrite it through this draft.

```markdown
## What
[v1][W2][feature] add Python ECharts and AntV G2 renderers; NEW-04 follows verified NEW-03B and retains the existing ECharts/AntV source scope.
## Why (links: issue #, plan item)
Python-only 0.1.0; issues #12 and #13; plan item NEW-04. Renderer source scope remains unchanged.
## Source branches consolidated
feat/renderers, fix/r20-antv-color-scale, fix/r23-count-channel, fix/r45-17-antv-subnormal, agents/r10-03-echarts-numeric-x, agents/r38-18-antv-source-review, review/r35-12-count-source
## Depends on (PRs that must merge first)
NEW-03B merged and verified on exact main; NEW-03A remains verified as its prerequisite.
## Files touched
python/deepviz/src/deepviz/engines.py, python/deepviz/tests/test_browser_acceptance.py, python/deepviz/tests/test_r23_count_channel.py, python/deepviz/tests/test_renderers_b.py, evidence/new04/**
## How tested (commands + results)
Use actual python/deepviz/tests/test_renderers_b.py, test_browser_acceptance.py and test_r23_count_channel.py; preserve targeted R20 color/domain and R23 count/extreme native-source acceptance, plus shared static/Plotly regression checks. Historical root tests/ anticipated paths and absent R20 test filenames are not delivered-file claims. Inspect the real8-PNG/native/browser evidence, console/runtime/network behavior; retain all full checks, fresh exact-head2 reviewer+2 tester reports, green CI, final size recount and non-author exact-main QA after prerequisite main acceptance. Prepared4f59 versus14539 measures978 text/15paths/8PNG only; not main acceptance.

## Risk & rollback
Shared renderer paths are serialized after NEW-03B; select existing ECharts/AntV and independent R20/R23/count/color/extreme-value source hunks only. Anticipated named test/evidence paths do not broaden source scope. Rollback: Revert squash; rerun renderer tests.
## Visual evidence (committed repository paths; embed every image)
Commit compact actual gallery output under `evidence/new04/**` and embed each final image path here. This template is not visual evidence.
## Checklist
- [ ] Actual full diff <=1,000 changed lines; no required tests omitted
- [ ] Rebased on exact dependency main and CI green
- [ ] Two independent reviewer and two independent tester reports target exact final head
- [ ] Actual output gallery committed and embedded
- [ ] Non-author exact-main QA recorded after merge
```

### NEW-05 - [v1][W3][feature] add recommendations and Deep Agents tools

- Action: preserve published preparation/source `release/v1/w3-python-tools` unchanged. Only after dependency main QA, prepare a fresh UNPUBLISHED true-rebased/scoped-selection current-main replacement (branch/PR TBD), publish once, and map all keeper paths/SHAs before superseding old; never force-push or merge main into the feature.
- Ordered cherry-pick source SHAs: `6731720cfc4c7b0a729c4958a7d2e2f4fe614107`. Apply mixed commits with `--no-commit`, stage only named hunks, and record paths. Never merge main into source branches.
- Labels: `v1`, `wave-3`, `type:feature`, `P1`, `planned`; update lifecycle state label. Rebase before review and rerun checks.
- Merge: squash.
- Filled PR body:

```markdown
## What
Implement the focused change described by NEW-05 in `05-merge-plan.md`.
## Why (links: issue #, plan item)
Required by owner-confirmed Python-only 0.1.0 scope; issue #16; plan item NEW-05.
## Source branches consolidated
feat/integrations
## Depends on (PRs that must merge first)
NEW-03A, NEW-03B, NEW-04
## Files touched
python/deepviz/src/deepviz/recommend.py, python/deepviz/src/deepviz/tools.py, python/deepviz/src/deepviz/__init__.py, python/deepviz/tests/test_tools_api.py, evidence/new05/tools-output.png, evidence/new05/report.json
## How tested (commands + results)
In a fresh `.[agents]` environment, construct, inspect and invoke the actual LangChain `StructuredTool` API, then run normalize -> recommend -> render through the real tool flow. These required tests must execute with zero skips. Separately, in a fresh base-only install without LangChain/Deep Agents, import core and prove optional integrations remain lazy without loading `langchain_core`; test_tools_api.py must construct/inspect/invoke actual StructuredTool and exercise the real API flow with installed [agents] and zero skips; full checks. Record final exact base/head, full numstat and actual evidence; no template or old-head check is a pass.

## Risk & rollback
1,341-line integration source; stage recommendation/tool API before MCP. Rollback: Revert squash; preserve renderer APIs.
## Visual evidence (committed repository paths; embed every image)
<!-- Replace with the exact-head test output artifact and committed repository path. -->
![Actual tested output](path/to/committed-artifact.svg)
## Checklist
- [ ] Rebased on latest main
- [ ] CI green
- [ ] Tests added/updated
- [ ] No unrelated changes
- [ ] Docs updated if behaviour changed
```

### NEW-06 - [v1][W3][feature] add safe stdio MCP server and CLI

- Action: preserve published preparation/source `release/v1/w3-python-mcp-cli` unchanged. Only after dependency main QA, prepare a fresh UNPUBLISHED true-rebased/scoped-selection current-main replacement (branch/PR TBD), publish once, and map all keeper paths/SHAs before superseding old; never force-push or merge main into the feature.
- Ordered cherry-pick source SHAs: `6731720cfc4c7b0a729c4958a7d2e2f4fe614107`, `d65dfc0fd807d0335b858476de8cdf7c6b958711`, `cd75c459ddba9f3d6bc0a5185b570af369fb4980`, `f48c72e26000560b48f3dfd137696fa9acf17637`, `91d62f4218302b3f3659a01611e76234398cdc98`, `6cba2d49eb4de82d5df64f790803e23c08f07b9d`. Apply mixed commits with `--no-commit`, stage only named hunks, and record paths. Never merge main into source branches.
- Labels: `v1`, `wave-3`, `type:feature`, `P1`, `planned`; update lifecycle state label. Rebase before review and rerun checks.
- Merge: squash.
- Filled PR body:

```markdown
## What
Implement the focused change described by NEW-06 in `05-merge-plan.md`.
## Why (links: issue #, plan item)
Required by owner-confirmed Python-only 0.1.0 scope; issues #17, #21; plan item NEW-06.
## Source branches consolidated
feat/integrations, fix/r14-mcp-json-budget, fix/r41-callback-admission, agents/r10-10-stdio-artifact-lifecycle, agents/r11-10-strict-mcp-boundaries
## Depends on (PRs that must merge first)
NEW-05
## Files touched
python/deepviz/src/deepviz/mcp_server.py, python/deepviz/src/deepviz/cli.py, python/deepviz/src/deepviz/tools.py, examples/, prompts/v1/, tests/test_mcp_cli.py, evidence/new06/mcp-output.png, evidence/new06/report.json
## How tested (commands + results)
In a fresh `.[mcp]` environment, test stdio initialize/list/call, safe artifact retrieval, malformed JSON and callback admission. Exercise the real integration tool call in the fresh `[agents]` lane; required integration tests must not skip. Separately run the base-only lazy-import control without LangChain/Deep Agents; report any unrelated optional-test skips explicitly. Use actual tests/test_mcp_cli.py for delivered tests; port required JSON-budget, callback-admission and portability cases there as needed. Historical test_integrations/R14/R41 file names are source/acceptance provenance, not a claim those files are delivered by PR #44. Record final exact base/head, full numstat and actual evidence; no template or old-head check is a pass.

## Risk & rollback
Shares package API/entrypoints; select Python MCP-only paths and fix callback order/capacity. Rollback: Revert squash; retain tools; stop MCP wave.
## Visual evidence (committed repository paths; embed every image)
<!-- Replace with the exact-head test output artifact and committed repository path. -->
![Actual tested output](path/to/committed-artifact.svg)
## Checklist
- [ ] Rebased on latest main
- [ ] CI green
- [ ] Tests added/updated
- [ ] No unrelated changes
- [ ] Docs updated if behaviour changed
```

### NEW-07 - [v1][W4][fix] harden Python render bounds and security

- Action: create fresh branch `release/v1/w4-python-hardening` from latest main; apply only listed files/hunks. Source branches: feat/hardening, fix/r12-dense-table-budget, agents/r10-01-correctness-regressions, agents/r10-02-security-boundaries.
- Ordered cherry-pick source SHAs: `d5b68c470416f93127c8187e8111d0d27d20b108`, `2b2709ec6846ad8e136641257e04b4ae48eded08`. Apply mixed commits with `--no-commit`, stage only named hunks, and record paths. Never merge main into source branches.
- Labels: `v1`, `wave-4`, `type:fix`, `P0`, `planned`; update lifecycle state label. Rebase before review and rerun checks.
- Merge: squash.
- Filled PR body:

```markdown
## What
Implement the focused change described by NEW-07 in `05-merge-plan.md`.
## Why (links: issue #, plan item)
Required by owner-confirmed Python-only 0.1.0 scope; issues #21, #23; plan item NEW-07.
## Source branches consolidated
feat/hardening, fix/r12-dense-table-budget, agents/r10-01-correctness-regressions, agents/r10-02-security-boundaries
## Depends on (PRs that must merge first)
NEW-03A, NEW-03B, NEW-04
## Files touched
python/deepviz/src/deepviz/engines.py, python/deepviz/src/deepviz/render.py, python/deepviz/tests/test_r12_table_budget.py, tests/
## How tested (commands + results)
Record exact commands and actual output after running; no pass may be claimed before execution.
## Risk & rollback
Renderer paths were changed in earlier waves; rebase on their merged SHAs. Import only Python hardening/test hunks. Rollback: Revert squash; stop release if safety gate fails.
## Visual evidence (committed repository paths; embed every image)
<!-- Replace with the exact-head test output artifact and committed repository path. -->
![Actual tested output](path/to/committed-artifact.svg)
## Checklist
- [ ] Rebased on latest main
- [ ] CI green
- [ ] Tests added/updated
- [ ] No unrelated changes
- [ ] Docs updated if behaviour changed
```

### NEW-08 - [v1][W5][test] complete Python release acceptance and docs

- Action: NEW-08 is a logical roll-up, not a broad omnibus PR. Preserve mapped published package/CI preparations; after prerequisites/main QA, use fresh UNPUBLISHED replacements with one publication and full keeper mapping. Remaining acceptance/docs needs focused claims before publication.
- Ordered cherry-pick source SHAs: `12e7b6109e7fa6eebabf9a20912fcaf06f56f5a7`, `e6a8a8c2126dc90f10de8a3b0b16a9eaad829478`, `5f7ab4cf0e3e43075e781a20344c40c57d6fc7f7`, `c799dc5e3a9ffbdd522cab96419c466f86e04401`, `f1e71035b1818bd280037efaa1394adf500139fb`, `146f0276323918307b642bc86d1414dbb3b686d9`, `06c04900466f66d7919b68a5c3626d94df248ea6`, `2b4f0a8a2de7540a53d8399c2b87bbdd19b137e6`, `ccb0bf0856cde5c6a866b9418a7b6fca66f2c7cf`, `dedb41fa8df3fdb90b845eef7a10b5fa4032872c`, `9bcf27dd0888778a6826fbd1f3203bc4652cec40`, and `8a10108752567f6d0faac700240c4acf77b32556` (only `tests/r13_probes/role15/test_reducer_source_ownership.py`; exclude agent-state/evidence/report files). Apply mixed commits with `--no-commit`, stage only named hunks, and record paths. Never merge main into source branches.
- Labels: `v1`, `wave-5`, `type:test`, `P1`, `planned`; update lifecycle state label. Rebase before review and rerun checks.
- Merge: squash.
- Filled PR body:

```markdown
## What
Implement the focused change described by NEW-08 in `05-merge-plan.md`.
## Why (links: issue #, plan item)
Required by owner-confirmed Python-only 0.1.0 scope; issues #19, #20, #22, #23, #24, #26, #27, #29 and #4; plan item NEW-08.
## Source branches consolidated
test/acceptance, test/aggregation-semantics, test/backend-antv, test/mcp-transport, test/portability, perf/verification, agents/r10-07-python-clean-distribution, agents/r10-11-python-scale-envelope, agents/r10-13-ci-negative-controls, agents/r10-14-assets-offline-provenance, agents/r10-15-owned-input-cleanup
## Depends on (PRs that must merge first)
NEW-01..NEW-07
## Files touched
tests/, python/deepviz/tests/, .github/workflows/, README.md, docs/capabilities.md, docs/architecture.md, docs/research/, docs/process/, SECURITY.md, pyproject.toml, python/deepviz/src/deepviz/py.typed, python/deepviz/src/deepviz/schemas/, python/deepviz/src/deepviz/prompts/, schemas/, prompts/v1/, scripts/performance_suite.py, docs/verification/performance.md, tests/test_performance_contract.py
## How tested (commands + results)
Full Python tests/Ruff/mypy/build; clean base/[columnar]/[mcp]/[agents] wheel and sdist installs; in the fresh installed [agents] lane, construct, inspect and invoke the real LangChain StructuredTool API and complete normalize -> recommend -> render with zero skips; in a separate fresh base-only install without LangChain/Deep Agents, import core and verify integrations remain unloaded; package resource/type-marker and entrypoint checks; five-engine and renderer-linked scale evidence with independent replication (#22); dated primary-source research including licensing/runtime/scale/output trade-offs (#19); exact-main CI (#20); package acceptance (#24); every-PR report/visual audit (#26); labeled/milestoned/dependency-aware process issue map and primary GitHub constraints (#27); publicly retargeted genuine focused-PR report provenance and gallery (#29); public #4 amendment deferring npm #25 and TS #14/#15 from 0.1.0 and explicitly waiving the unmet historical 900-issue criterion for this release with real counts only and no fabricated tickets/closures. Record final exact base/head, full numstat and actual evidence; no template or old-head check is a pass.

## Risk & rollback
Consolidate acceptance after code; omit duplicate/RED tests until fixed; exclude agent-state/evidence dumps. Rollback: Revert acceptance/doc commit only; stop release and repair CI.
## Visual evidence (committed repository paths; embed every image)
<!-- Replace with the exact-head test output artifact and committed repository path. -->
![Actual tested output](path/to/committed-artifact.svg)
## Checklist
- [ ] Rebased on latest main
- [ ] CI green
- [ ] Tests added/updated
- [ ] No unrelated changes
- [ ] Docs updated if behaviour changed
```


## Reusable PR body template (verbatim)

```markdown
## What
## Why (links: issue #, plan item)
## Source branches consolidated
## Depends on (PRs that must merge first)
## Files touched
tests/, python/deepviz/tests/, .github/workflows/, README.md, docs/capabilities.md, docs/architecture.md, docs/research/, docs/process/, SECURITY.md, pyproject.toml, python/deepviz/src/deepviz/py.typed, python/deepviz/src/deepviz/schemas/, python/deepviz/src/deepviz/prompts/, schemas/, prompts/v1/, scripts/performance_suite.py, docs/verification/performance.md, tests/test_performance_contract.py
## Risk & rollback
## Visual evidence (committed repository paths; embed every image)
<!-- Replace with the exact-head test output artifact and committed repository path. -->
![Actual tested output](path/to/committed-artifact.svg)
## Checklist
- [ ] Rebased on latest main
- [ ] CI green
- [ ] Tests added/updated
- [ ] No unrelated changes
- [ ] Docs updated if behaviour changed
```

Do not close source branches during this planning run. Close only after the replacement PRs are merged and their source content is preserved.

## NEW-08 mapped package and CI sub-PRs (local amendment)

| Child / draft | Branch / owner | Dependencies | Reviewers / testers | Exact claimed paths / mandatory output |
|---|---|---|---|---|
| NEW-08-PACKAGE / #45 | `release/v1/w5-python-package` / IMP-08 | NEW-01..NEW-07, including both NEW-03A and NEW-03B, merged and verified on exact main. | REV-03 + REV-04; QA-02 + QA-03 independent non-author reports on this sub-PR exact head | `pyproject.toml`, `python/deepviz/src/deepviz/py.typed`, `tests/test_release_package.py`, `evidence/new08-package/installed-output.png`, `evidence/new08-package/report.json` |
| NEW-08-CI / #46 | `release/v1/w5-python-ci` / CI-01 | NEW-08-PACKAGE plus NEW-01..NEW-07 (both renderer children) merged and verified on exact main. | REV-03 + REV-04; QA-02 + QA-03 independent non-author reports on this sub-PR exact head | `.github/CI.md`, `.github/workflows/python-release.yml`, `evidence/new08-ci/browser-output.png`, `evidence/new08-ci/report.json` |

These are non-ready drafts: required actual PNG/JSON is absent at the audited heads. Use tested installed-package output for #45 and actual CI/browser output for #46; status diagrams do not satisfy the image requirement. Recount the complete fixed/evidence head under 1,000 lines and restart exact-head 2+2/CI after every change. Final NEW-08 acceptance/research/process/docs remains separately incomplete.

Historical PR47/PLAN-CHANGE-02 budget (not this checkpoint): <=1,200 changed lines across the prior11 context paths plus only the existing SVG; ad540340 measured+737/-262=999 is historical, leaving201 lines solely for coherent consistency/policy/status and actual tested visual corrections. Recount the final full diff; no product scope or gate waiver.

Historical pre-PR48 instruction capture (2026-11-28): NEW-01 replacement PR is TBD: plan2 FIRST, correct the two artifact provenance records and every discovered boundedness/work-budget regression, true-rebase the unpublished branch onto resulting main, verify zero feature merges and all fresh gates, then one publication. Rebase checklists refer only to unpublished replacements; never force-update old published drafts.

Historical post-PLAN2/pre-PR48 capture (2026-11-28): Living status: PLAN2/PR47 is merged/fully gated atb5; fix_norm private b5 finalization proceeds under existing rules. STATUS-CHECKPOINT-01 alone is held for actual NEW01 main-QA batching, ordinary1000 cap; no future feature acceptance or source change.

Historical 20eb/PR49 source capture (2026-11-28; superseded by the current 2026-11-29 checkpoint, retained verbatim below):

Current material status: Issue #30 CLOSED completed12:28:45Z/readback12:28:50Z on unchanged mainb5; numeric acceptance only, not #5/NEW01/release. Fresh TRI census35genuine=33open/2closed,12PRrecords excluded,9openP0=[1,4,5,8,14,20,21,23,26] with14deferred. Exact final65b `65b6e84ec6654188dc36940e9beeb5b365917b6c` on code8339/baseb5 has **2review+2test LOCAL PASS, rootverified/localgatecomplete ONLY**. TEST1 qa02:407/127zero-skip,16selectors/22newArrow/13schema no-read/no-open,Ruff/mypy3/build/Twine/4smoke/pipcheck,independentALL36927records/9forms(hash52aa2103...),actualrecipe+PNG PASS. TEST2 tester_norm:source407/127zero-skip and4first-project-install consumers,wheel+sdist base(noPyArrow/lazy/actionableerror) and[columnar]405portable/127formats/22newEACHzero-skip;2checkout-onlyassertions pass source407,no functionalcasesdropped,exactmodule/archivebytes/9forms/artifacts PASS. No findings. **PR48 NEW01component MERGED_MAIN20eb_VERIFIED; formalGitHubapprovals0; combinedfeaturesN.** One nonforce push/four role-correct unique comments/body+SVG+JSON readbacks complete. Root accepted exact65b first-auto focusedCI3/3SUCCESS(run46156330506/attempt1), noPyArrow/notcolumnar/fullreleaseCI. All4 remotebindings accepted; RM_READY_APPROVED_CONDITIONAL_INT_FRESH_PREFLIGHT. INT02 actual preflight/ready/ONE squash PASS:20eb soleparentb5/tree65b at15:09:47Z, refs79/sourcebranches/old40 preserved. MAINauto push CI46158395114/1 all3SUCCESS(noPyArrow). QA01 attempt1 source398/9/0 preserved/classified QA_ENV_SETUP_INCOMPLETE; fresh full-declared wheel[columnar]-only UTC/plain PASS, product defect not reproduced/currentresolver. RM accepted scoped NEW01 exactM1 mainQA d511+034/ccf: source407/installed405 zero-required-skips plus original exploration/4smokes/visual/finalbinding/base-native/validURL PASS. NEW01_COMPONENT_MERGED_MAIN20eb_VERIFIED; combinedNormalization/Arrow rows stayN pendingNEW02(+ArrowenabledCI), #5/#7/#8/#22open/noWave1exit. NEW02dependency unlocked but construction notdispatched/freshbase after separatecontextcheckpoint. PublicmainQA comment7241852801/QAstatusline proof complete (canonical receipt65d); #6eligibility/old40disposition PENDING separateauth. Same2745/10claims/combinedfutureN/#30census; scopedN01accepted/noWave1exit or issueclosure.

### Superseding NEW-03A replay route - C/R/S

After the context-only amendment is accepted on actual main, dispatch three sequential candidates. STATUS-CHECKPOINT-02 was already accepted by PR51/main8c9 (CI run 46236723722; non-author QA 67/67); PR52/main31c is the current context base. Do not repeat that checkpoint or create a self-head loop. R/S still require fresh exact-scope product GO after C acceptance:

1. **C ? context amendment:** the seven paths named in `19-new03a-repair-plan-change.md`; no product source or test payload changes.
2. **R ? replay dependency:** exactly `python/deepviz/src/deepviz/_replay.py` and `python/deepviz/tests/test_replay.py`. It exposes the private `replay_source(data, child_paths)` / `ReplaySession.for_child(index)` boundary, preserves the caller-selected ordered union snapshot, and owns bounded tape/reader cleanup.
3. **S ? static integration:** the existing NEW-03A authorized renderer/test/evidence paths from the actual accepted R main. Replace the eager Mapping comprehension and drain-before-yield adapter while preserving public `render()`, both engines, existing output ownership, limits and gallery provenance.

R and S each use an ordinary <=1,000 changed-text-line cap. Every candidate starts from the actual accepted predecessor, never a predicted hash or frozen failed capture.


### PLAN-CHANGE-NEW03A-REPLAY-LATE-ALIAS-03 - C2 private context candidate

Owner reply ``1` `` was acknowledged by RM-01 as option 1: capture genuinely late-discovered alias fields at first discovery. This is an actual semantic decision; C2 governance and product gates are still pending. C context PR53 is accepted on actual main `0579af5849ece9bc3ed184edf203729fd22ebee6`. This C2 draft starts from that exact live-verified main, uses only the same seven existing context paths, and has the ordinary <=1,000-line context cap. It is not a new status-checkpoint or diagram task.

Before first exposure of a yielded record, discover and snapshot in dashboard child order the union of selected routes and alias identities discoverable in the current exposed/materialized record through permitted selected access. Do not deliberately leave currently available selected generic wrappers or aliases unregistered. Already captured field values and captured container identities/topology remain authoritative and immutable. Only aliases or unseen fields genuinely revealed by later permitted lazy observations use first-discovery capture: read only those new fields from the corresponding retained source object, retain their captured values, and replay those same values later. Do not retroactively reread captured getters, rewrite earlier topology, probe globally unselected branches, or advance a future source prefix to learn aliases. Canonical normalization still owns formats, errors, path diagnostics, inference, reductions and existing limits.

This specifically supersedes the impossible universal retroactive first-exposure union obligation in the prior C19/design-v3 rule once C2 is accepted. All other semantics, limits, APIs, supported providers, source histories, four mandatory original repairs, 14 feature flags and G1-G4 remain unchanged. The old universal statement and original hashed artifacts/reports are retained as historical captures, not rewritten or relabeled as passing. No upfront alias-map input, new public API, provider, unsupported-input exclusion or required-test reduction is introduced.

Independent REV-04/RES-01 static proof: `C:/Users/bagma/AppData/Local/Temp/deepviz-release-resume-20261129/NEW03A-R1-independent-contract-reviews/REV04-RES01-future-alias-contract-20261129T1835Z.md`; SHA256 `c4f260b1768f2b86cc3b87f4a5e884642cfdc3045aaf77cea617f4d9e5a6dd79`. The Mapping membership 1-versus-2 getter-count caveat is retained; the contradiction concerns required access before exposure, not a literal executed result. No target execution was performed for that proof. R0 `13ce3b24f9ed1c332dbe3eacb37dba8f9e00c2c9` remains frozen CHANGES_REQUIRED, not accepted.

RM-01 APPROVED fresh named NEW03A-R-REPAIR-1350-01: a maximum of 1,350 complete changed text lines for R only, across exactly python/deepviz/src/deepviz/_replay.py and python/deepviz/tests/test_replay.py. Current necessary non-policy repairs measure1,000; the bound technical proposal estimates1,195-1,310 complete lines for mandatory alias/method repairs and regressions. This future exception activates only after accepted C2 and fresh exact-scope R source GO. It is not a transfer of historical1,100/PLAN2 or a general R/S increase; S and every other candidate retain1,000. No extra50-100, test reduction, required skip, code golf, provider/dependency or scope expansion is authorized. Stop and report if the necessary complete change cannot fit1,350.

Root current dispatch separately authorizes an ordinary private single-parent C2 commit/freeze after verified checks and unchanged live parent0579. It supersedes only the approval receipt private_context_commit_authorized:false field; no publication, push, PR, ready, merge, tag, product source GO or release authority follows. Fresh exact-head two-reviewer/two-tester context reports, applicable CI, eligible sequential INT and non-author actual-context-main QA remain mandatory. Only after accepted C2 may RM issue fresh exact-scope R1 source GO/rebase and changed-input package/runtime verification. C2 draft preparation alone authorizes no R1 source change, R/S publication or merge, S source, tag, issue closure or release.

C2 sequence: bind the approved technical/size decision; privately freeze/review the seven-path context candidate only under fresh authority; publish/integrate with unchanged context gates; accept exact C2 main; only then dispatch R1 work on the accepted predecessor. R remains the same two-path replay dependency; S retains the existing static-integration claim and ordinary 1,000 cap. No old product stage is replayed for this context-only candidate.

RM approval: `C:\Users\bagma\AppData\Local\Temp\deepviz-release-resume-20261129\C2-RM1350-approval-20261130.json` SHA256 `1a6be8ab353aa06e8cb4bd66314816f3e5ce3db40f1a2f9d35e1e3a5a6f07c0a`. Technical proposal: `C:\Users\bagma\AppData\Local\Temp\deepviz-release-resume-20261129\R1-first-discovery-proposal-20261130\technical-proposal.md` SHA256 `050241b6b97a58c8cff0bd2b203e712de6c87a222934b9fc3a22af428e13fae0`; its external TextIO addendum SHA256 `0dc8c301f5306d4b5d60a3fd79229f7ae70523de725bc0d5c80b86a84ba99122` supersedes only the proposal's blanket text-blocker conclusion. QA03 method report SHA256 `82b8244390dff85b8b8dd2bd4bc572bd967043243bfc9c79ee0ab1580acb7721` (JSON `eaabb2b065f7e7f13cda11e0c169c554af5f113f861167aaaeb7fb3a9bf53da9`) confirms QA03-TEXT-01/02 each raw1 with controlsPASS; prior observer-harness raw1 and artifacts remain separately retained. These are unresolved repair obligations on R1, not repaired-candidate acceptance.

Canonical TextIO obligations stay unchanged: CSV/TSV/JSONL use iteration; JSON/auto use source.read() with no size argument. The first actually selected whole-read operation may invoke that same source operation after cached line data; requesting the entire logical tail permits consuming that remaining tail. Preserve operation-family errors, original iterator framing, direct readline versus iteration separation, ownership and all canonical formats/errors. The private read(2) argument-sensitive thought experiment is outside the canonical consumer profile; it is not a new universal IO-emulation promise, TextIO waiver, input exclusion or remaining blanket blocker. Actual source correctness remains a later R gate. Existing metadata/source/payload/work limits and charging remain mandatory; no new RSS bound on caller-allocated graphs is asserted.


### PLAN-CHANGE-NEW03A-R3-SIXFINDING-SIZE-04 - C3 private context candidate

C2 PR54 is context-only accepted on actual main `928f88a6740d59f3b44227d409263a10d6fd60df` (tree `bbc36c286ee56fd709a92859044351657b1032a5`); product R is not accepted. C3 starts from that exact live-verified predecessor, changes only the same seven existing context paths, and retains the ordinary <=1,000 complete changed text-line/zero-binary context cap. Every earlier YAML value/type/order/list prefix and Markdown capture, including C2 and `NEW03A-R-REPAIR-1350-01`, remains historical and unchanged.

R2 frozen `15b3e4524f8ea24ff5ab389876fd6b0f58ea9feb` was author-qualified at 624 source PASS including its 67 replay cases; do not add those 67 again. Both genuine reviewers returned CHANGES_REQUIRED on six executed native-control findings: REV01-RETENTION-01 (rejected text retained by cached traceback), REV01-DEPTH-02 (64-component selector consumes record depth), REV01-MEMORYVIEW-03 (live mutable backing), REV04-LIST-PREFIX-POISON (skipped Mapping touched), REV04-GQL-ERROR-FIRST (selected getter precedes fatal admission), and REV04-WHOLE-READ-STOP (StopIteration converted to EOF). QA02's five first-discovery cases passed only that scope; QA01 runtime was not dispatched on known-bad R2. R2 is NOT ACCEPTED/NOT PROMOTABLE.

The current R3 draft is STOPPED and all six fixes are DRAFT/UNVERIFIED: source 668 plus existing tests 682 equals the old 1,350 cap; six prospective regression functions/eight cases add 90 lines, producing measured complete 1,440 (668 source + 772 tests). All 67 prior cases remain. One legitimate shared-fixture 16-line saving already offsets 16 source repair lines. A bounded independent static pass found no obvious safe readable 90-line saving, only an optional 2-3-line cleanup;1,440 is measured, not mathematically minimal. No new R3 runtime, quality, package proof or commit exists; the90-line body is external prospective evidence, not delivered product tests.

RM-01 approves new named future proposal `NEW03A-R3-SIXFINDING-1450-01`: maximum 1,450 complete changed text lines across exactly `python/deepviz/src/deepviz/_replay.py` and `python/deepviz/tests/test_replay.py`, limited to this same six-finding repair and inherited mandatory obligations. The 10-line margin beyond measured 1,440 is only for necessary quality/type/regression clarity. Preserve all 67 existing cases and commit all six new functions/eight regression cases; no required skip/xfail, weakened assertion, test removal, code golf or feature/path/provider/dependency expansion. Stop and report if necessary complete work exceeds 1,450; no automatic extra allowance. S and every other candidate remain 1,000. This new explicit governed proposal does not transfer historical 1,100/PLAN2/C2 allowances or rewrite the old 1,350 capture.

Activation requires C3 accepted on actual main through fresh exact-head two independent reviewers and two independent testers, applicable CI, eligible sequential INT and non-author actual-context-main QA, AND fresh exact-scope R source GO from that accepted actual main. The current R3 stop remains in force: drafting or privately committing C3 does not authorize adding 90 lines, resumed product runtime or a product freeze. Future product qualification must prospectively close all six findings with retained tests and fresh exact-H source/quality/package and independent gates; no old-H RED/PASS/build/QA transfer.

Owner literal choice 1/RM acknowledgement and C2 semantics stay fixed: before exposure, discover/register and dashboard-order snapshot every currently discoverable child-selected route/co-visible alias through permitted selected access, including available selected generic wrappers; preserve captured positive/negative fields and container identities/topology. Only genuinely later unseen fields use first capture from the corresponding retained source object and replay those values. No getter rereads, unselected probes or future-prefix lookahead. Canonical formats/errors/path/inference/reductions/providers/API/default limits/accounting/ownership, four original static repairs and dependency order remain authoritative; no new RSS/general IO promise. All 14 feature flags stay 2Y/12N and G1-G4 remain pending.

Root authorizes only one ordinary private sole-parent 928f C3 commit/freeze after context checks and fresh live-parent verification. No push, PR, ready, merge, R/S source resume, issue closure, feature promotion, tag or release follows. Approval `C3-RM1450-six-finding-size/RM-approval-C3-future-R1450.json` SHA256 `a9177d091f5caa21b3de04ce91721fe1bd18720a3365f7ff76caae6f51b49894`; context GO `C3-RM1450-six-finding-size/ROOT-GO.C3-context-source.json` SHA256 `fdf813b98c9e5cf3c63affc5dac3b07cd1974aabf8fa1a975e75769705520f0a`. All relative evidence locators here use external root `C:/Users/bagma/AppData/Local/Temp/deepviz-release-resume-20261129`; complete bindings are in C19 and the appended canonical C3 record.

C3 publication is not authorized by this source dispatch. The later plan-change PR must bind its actual frozen seven-path H/tree, fresh exact-head 2R/2T and applicable CI; the eligible integrator must prove parent/tree and route non-author actual-context-main QA before RM acceptance. Keep the rejected R2 and stopped R3 checkpoints intact.
