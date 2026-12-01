# DeepViz 1.0.0 decisions

Every release decision, newest last. Each entry gives the date, the decision, the reason and what it costs if it turns out wrong. Scope tags: `fix-for-1.0` (defect fixed before release), `add-for-1.0` (new capability accepted for 1.0.0), `post-1.0` (deferred, with a reason).

## Owner decisions (fixed)

- Target is v1.0.0 on `main`, with everything valuable from the archived feature branches brought onto `main`.
- Benchmarks: AntV's agent chart tools for single charts, Grafana for dashboards.
- Full testing, with real images posted to PRs and to the release and inspected by an agent.
- Tag `v1.0.0` and create the GitHub Release once every definition-of-done item passes.
- Reserved for the owner: publishing to PyPI or npm, repository settings, deleting anything, contract changes that remove or rename a field, kind or engine, and pulling MCP 2.x (#73) into 1.0.0.
- The "900 resolved issues" target is dropped (#28, closed as not planned).

## Wave 0 (2026-12-01)

**D-001 Review policy for this release.** Every PR gets one independent reviewer report at its current head. PRs that change rendered output also get a visual QA sign-off with scorecard rows. For other PRs, the reviewer's test rerun plus release QA's check on `main` after the merge fill the tester role. The PR template's four-row evidence table is filled with the roles actually used and marks unused rows "n/a (D-001)". Reason: the earlier two-reviewer, two-tester rule (#26) produced reports instead of merges; one independent reviewer plus a QA check on `main` keeps independence without stalling. Cost if wrong: a defect slips past a single reviewer; mitigated by release QA on every new `main` SHA and the full matrix at the release candidate. The PR template and #26 are updated to match in Wave 1.

**D-002 Benchmark screenshots stay off `main`.** Reference screenshots of AntV and Grafana pages are stored on the never-merged `evidence/q1` branch. `docs/research/benchmark/` on `main` holds the analysis with each source URL, access date and a link to the screenshot. Reason: those images belong to third parties under licenses other than this project's MIT license, so the product repository should not redistribute them. Cost if wrong: readers follow one extra link.

**D-003 Local resource budget.** The laptop starts this run with about 0.7 GiB of available RAM (other applications hold most of it), below the 1.5 GiB floor. Heavy local jobs (full Python suite, any Chromium run, `npm ci`, `npm test`, `pip install`, builds, scale runs of 1M rows or more) take one of four lock-file slots: one full suite (release QA only), two browser runs, one build. The second browser slot opens only while available RAM is at least 1.5 GiB, and no heavy job starts while available RAM is under 800 MB. Everything else runs focused tests locally, and CI carries the full matrix. Reason: parallel full suites under memory pressure caused flaky failures before. Cost if wrong: slower local feedback.

**D-004 MCP 2.x stays post-1.0.** #73 moves to the `post-1.0` milestone, as the owner decided. Reason: owner decision; `mcp>=1.12,<2` remains the supported range.
