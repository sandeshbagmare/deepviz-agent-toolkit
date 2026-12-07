# Working on DeepViz

These rules apply to every contributor, human or agent. They supersede the earlier process documents, which are now history only. Those documents are the status, resume and coordination files and round task files of the earlier multi-agent rounds, and the 0.1.0 plan and review checklist under `context/release-0.1.0/`. Release records live in [`docs/release/`](docs/release/README.md), and the decisions behind these rules are in [`docs/release/decisions.md`](docs/release/decisions.md).

Each role ID (LEAD, AUD, CORE, R1, R2, R3, DASH, AGT, TS, Q1, Q2, DOC) names one area of responsibility for the 1.0.0 release. The table under "Ownership" says what each role owns. "The lead" means the release lead, LEAD.

## Delivery

1. `main` is the only delivery target. A change is delivered when it is merged to `main`, CI is green on that exact SHA, and someone who did not write the change has tested it there.
2. Only the lead merges to `main`, pushes tags, closes issues and creates releases. Everyone else works on their own branch and opens a pull request.
3. Merged, tested code is the progress metric. Reports support merges; they never replace them.
4. Some actions need the project owner's approval, and the lead asks for it:
   - publishing to PyPI or npm;
   - repository settings: branch protection, visibility, secrets, Actions permissions, security reporting;
   - deleting branches, tags, worktrees or files someone else created (the lead may delete the branch of a PR it merged when that branch was created for the PR);
   - contract changes that remove or rename an existing field, kind or engine (additive changes follow the contract procedure under "Ownership");
   - adding MCP 2.x support to 1.0.0.

## Evidence

- Look at real output before and after every change. Open the PNG, SVG and HTML screenshots and write down what you see. A file existing is not a pass, and a page without console errors is not a visual pass.
- Never invent results. If you did not run something, say "not run"; if you skipped it, say "skipped"; if you do not know, say "unknown". A red test stays red until the code is fixed; never weaken a test to make it pass. If a test encodes an outdated policy, change it only after the decision is recorded in `docs/release/decisions.md`, and say so in the PR.
- Record exact commands, exit codes, pass/fail/skip counts, elapsed time, the source SHA and artifact paths.
- Do not commit screenshots to product branches, because a squash merge would carry them into `main`. Push evidence images to a never-merged orphan branch `evidence/<role>`, one folder per PR or QA run, each image at most 1,600 px wide and about 300 KB. Embed them with `raw.githubusercontent.com` URLs pinned to the evidence commit. The exceptions are the curated gallery in `docs/gallery/` and the README images, which are regenerated from the release SHA.

## Ownership

One task, one branch, one worktree, one owner. Name the branch `v1/<role>/<topic>` and title the PR `[v1][<ROLE>] <summary> (#<issue>)`.

| Role | Owns |
|---|---|
| LEAD | `AGENTS.md`, `docs/release/decisions.md`, `docs/release/README.md`, merges, tags, releases, closing issues, and anything not listed below |
| AUD | `docs/release/branch-reconciliation.md` and `.json`, `docs/release/issue-map.md` |
| CORE | `models.py`, `normalize.py`, `recommend.py`, `schemas/`, `scripts/export_schema.py`; in `engines.py`: `ENGINES`, `safe_json`, `_number`, `_MAX_TABLE_CELLS`, `_MAX_TABLE_BYTES`, `_table_budget`, `channels`, `_groups`, `_geometry`, `_boxes`, `_histogram_values`, `_histogram`, `_tiles`, `_heatmap`, `_fallback`, `native_spec` |
| R1 | in `engines.py`: `matplotlib_figure`, every `_mpl_*` and `_MPL_*` name, `_fit_xticks`, `_y_unit`, `_scaled_label`, `_HUGE_Y`, `MARKERS`, `LINESTYLES`, `DASHES`, `_vega`, `_vega_title`, `_iso_dates` |
| R2 | in `engines.py`: `_plotly`, `_PLOTLY_LICENSE`, `_echarts`, `_echarts_weights`, `ECHARTS_URL` |
| R3 | in `engines.py`: `_antv`, `_outward_label`, `ANTV_URL` |
| DASH | in `engines.py`: `browser_html`, `PALETTE`, `_colors`, `_label_color`, `_wrap`, and the theme and design-token names `THEMES`, `SEQUENTIAL`, `DIVERGING`, `FONT_FAMILY` and `_theme`; `render.py` |
| AGT | `tools.py`, `mcp_server.py`, `cli.py`, `__init__.py`, `prompts/v1/`, `examples/*.py`, `examples/mcp-config.json` |
| TS | `packages/deepviz/**`, root `package.json`, `package-lock.json` |
| Q1 (visual QA, no product code) | `docs/release/visual-*`, `docs/research/benchmark/`, `docs/gallery/`, `tests/gallery/`, `scripts/verify_visual.py` |
| Q2 (release QA, no product code) | `docs/qa/release-1.0.0-*.md`, `docs/qa/TESTING-HANDOFF.md`, `docs/release/agent-scenarios.md` |
| DOC | `README.md`, `CHANGELOG.md`, the Markdown files directly in `docs/` (such as `docs/capabilities.md` and `docs/architecture.md`), `docs/research/` except `benchmark/`, `SECURITY.md`, `examples/README.md`, `.github/**`, `pyproject.toml` |

The Python module names in the table (`models.py`, `normalize.py`, `recommend.py`, `engines.py`, `render.py`, `tools.py`, `mcp_server.py`, `cli.py` and `__init__.py`) are in `python/deepviz/src/deepviz/`. Every other path, including `README.md`, `CHANGELOG.md`, `SECURITY.md` and `pyproject.toml`, is relative to the repository root. A new top-level name in `engines.py` belongs to the role that adds it, and the PR that adds it says so.

- Edit only the region you own. Inside `engines.py` ownership is per function or constant. Never reformat, reorder, rename or tidy code you do not own. Do not run formatters across the repository; run `ruff check --fix` only on files you own.
- To touch anything else, ask the lead for a claim (`CLAIM <path or function> for <task>`) and wait until the lead grants it. A claim has one holder at a time and ends when the PR merges or is abandoned. If two roles need the same function, its owner makes the change on request.
- If another role's region blocks you, record the request, send it to the lead, and meanwhile work on another part of your task. When two PRs conflict, the later one rebases and the region's owner resolves the conflict.
- Hot files:
  - `CHANGELOG.md` and `README.md` change only through DOC; put a `Changelog:` line in your PR body instead.
  - `pyproject.toml` and `.github/workflows/*` belong to DOC, and dependency changes go through the lead with a reason.
  - `package-lock.json` changes only through `npm install` or `npm ci`.
  - `schemas/*.json` and `python/deepviz/src/deepviz/resources/chart-spec.schema.json` are generated by `scripts/export_schema.py` and never edited by hand.
  - Editing an existing test file needs a claim, because most test files cover more than one role's code (for example `tests/test_acceptance_matrix.py` and `python/deepviz/tests/test_render.py`).
- Each role owns the tests for its area. New tests go in new files named `test_v1_<role>_<topic>.py` (Python) or `v1-<role>-<topic>.test.mjs` (npm), and need no claim.
- Contract changes go first and alone, as their own PR, before dependent work starts:
  1. Edit `models.py` and run `python scripts/export_schema.py`.
  2. Rebuild the TS package (the build syncs the schema) and update the TS models.
  3. Run the Python and TS parity tests and the schema checks (`python scripts/export_schema.py --check`, `npm run schema:check`).
  4. Update the docs.
- Never delete, reset or clean other people's work: branches, tags, worktrees or uncommitted files.

## Working practice

- At the start, read the task, check `git status`, `git log -1` and `git rev-parse origin/main`, and write the acceptance criteria in your own words.
- Establish a baseline first: reproduce the bug or render the current output and look at it. For a bug, write a failing test first and keep its red output.
- Keep PRs small: one concern each, about 400 changed lines or fewer excluding generated files.
- Time-box an investigation to about 45 minutes. Then report what you know, what you tried and a precise question.
- File a follow-up issue for anything outside your task instead of fixing it on the side. Search first (`gh issue list --search`) and keep to one issue per root cause. PRs say `Refs #n`, not `Fixes #n`; the lead closes issues once the fix is verified on `main`.
- Before opening a PR and again before merge, run `git fetch origin` and `git rebase origin/main`, then rerun the focused tests. Force-push only your own branch, and only with `--force-with-lease`. Never push to `main`, and never rebase or push someone else's branch.
- To finish:
  1. Rerun the focused and affected tests.
  2. Run `python -m ruff check` and `python -m mypy`.
  3. If the contract moved, run the schema checks.
  4. Capture images.
  5. Open the PR.
- Run long commands in the background with output to a log file. Never kill a process you did not start, and do not poll in tight loops.
- Run at most eight subagent sessions concurrently, excluding LEAD (owner instruction; D-037). LEAD alone admits or resumes workers. Distinguish running workers from blocked, failed, paused and completed ones before assigning a slot; old port or slot labels do not grant extra capacity. Preserve saved work during an outage instead of repeatedly launching replacements.
- Give each pytest run its own `--basetemp` and `-p no:cacheprovider`, so parallel runs cannot delete each other's directories. Set `MPLBACKEND=Agg` and `PYTHONUTF8=1`. Keep `PYTHONPATH` unset with editable installs.
- Run `npm ci` and `npm run build` in the checkout first: the Python parity tests fail by design when `packages/deepviz` is present but unbuilt.
- Keep each file's existing line endings, because some files are stored with CRLF or mixed endings (check with `git ls-files --eol <path>`). New files use LF. Before committing, run `git -c core.whitespace=cr-at-eol diff --check` and check that `git diff --stat` shows only the lines you meant to change.
- Never print, log or commit tokens, and never pass them as command-line arguments.
- Windows PowerShell 5.1 has no `&&` or `||`: use `;` and check `$LASTEXITCODE`. `ConvertFrom-Json` returns a JSON array as one object, so assign the result to a variable before counting it. Prefer `gh ... --json` and parsing the JSON over complex `--jq` quoting.

## Pull requests, review and merge

The author delivers:

- a linked issue (create one if none exists; one root cause per issue);
- a PR body following `.github/PULL_REQUEST_TEMPLATE.md`, which includes:
  - a summary and its limits;
  - before and after images for output changes;
  - a correctness explanation;
  - the exact verification commands and their results;
  - the independent evidence table, listing the reviews actually done as decision D-001 sets out: one independent reviewer report, plus a visual QA sign-off for PRs that change rendered output, each with its session ID and the full 40-character head SHA;
  - a `Changelog:` line;
- CI green on the PR head (both workflows run on pull requests).

Independent checks:

- **Reviewer.** Someone who did not write the change:
  - reads the diff and the connected code;
  - checks ownership;
  - reruns the focused tests at the PR head;
  - opens the images;
  - posts a PR comment with the verdict (APPROVE or REQUEST CHANGES), findings with file and line, the exact SHA reviewed, and what was not checked.

  The comment is a report, not a GitHub approval.
- **Tester.** For PRs that change rendered output, visual QA posts a sign-off with scorecard rows. For other PRs, the reviewer's test rerun plus the release QA check after merge fill the tester role.
- A fix after review creates a new head, and only a review of the current head counts. One exception: when the branch is only updated with `main` and the update has no conflicts, the earlier review still counts if the PR's own diff is unchanged and CI is green on the new head (decision D-022).

The lead merges one PR at a time when:

1. the PR head contains current `main` (`git merge-base --is-ancestor origin/main <head>` succeeds); if it does not, the branch is updated with `main` (the author rebases, or the lead runs `gh pr update-branch`) and CI runs again on the new head;
2. CI is green on that exact head;
3. the reviewer approved that exact head, or an earlier head under decision D-022; output-changing PRs have the visual sign-off; and no P0 or P1 finding is unresolved.

Merges are squash merges (`gh pr merge <n> --squash --delete-branch`); the lead deletes only branches created for that PR. After each merge the lead confirms that `main` moved to the new SHA with the same tree as the PR head, and release QA runs a focused check on it. If `main` goes red, the PR is reverted through a revert PR, unless a one-line fix is ready within 30 minutes.

An infrastructure failure is not a passing check. Pause subsequent merges, record the failed job and reason, and verify any rerun on the same SHA. Neither a disconnected CI watcher nor an earlier green PR run establishes that `main` is green (D-028).

Severity:

- **P0**: wrong data, security hole, crash or data loss.
- **P1**: essential information missing or misleading (a missing gauge value, a mislabeled measure, an unreadable chart).
- **P2**: readability or layout defect.
- **P3**: cosmetic.

P0 and P1 block a release. A P2 is fixed, or the lead explicitly accepts it with a reason. A P3 may move to post-1.0.
