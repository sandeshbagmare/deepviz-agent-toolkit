# PR #137 — one remote CORE path-message QA execution

**Candidate QA: PASS. Workflow independent review: PENDING.** This is a non-author execution report, not a review approval, merge authorization, final-main delivery, or final release acceptance.

- Operator/session: Q2-CORE-REMOTE-QA `ses_dc254fc9effeDoVDHWPiBhDN4I`, not the CORE implementation author.
- Requested and actual product commit: `57e89167cc7e8a81e99dfe628b6e149f070e9b5f`.
- Executable workflow commit: `2fbf5fe672d827a89a75ace945ca3675aa5c72e1`.
- Evidence lineage BASE: `580e1010696bccbafdf9f6b70af5d3bd352ed24d`; orphan root `ec5182ddd0585b0e0ff4c3f62b1751c844528864`, no product merge-base.
- Evidence branch: `evidence/q2-core-path-20261204`; this directory's containing evidence commit is separately pinned in the PR report. It is not the product commit or the executable workflow commit. Never merge this branch into product.
- Workflow: `.github/workflows/core-path-focused-qa.yml`, registered ID `440125244`.
- Run: https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47201300617 — push, attempt 1, SUCCESS; one execution, no retries or redispatch.
- Artifact: https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47201300617/artifacts/15771932186 — `core-path-focused-qa-47201300617-1`, 9,255 bytes; GitHub expiry `2026-12-17T20:56:58Z`.
- Actual downloaded ZIP digest, equal to GitHub's digest: `sha256:c47f12942d3f5e2c60cc4d72a5ce9691ed015fe0e7a265f2f2ea914a57d9ebea`. Downloaded once; original ZIP copied byte-for-byte to this directory.

## Actual execution

Python `3.12.16 (main, Oct 26 2026, 02:48:44) [GCC 15.2.0]`; both import binding and `pytest.main` ran in PID `2418`. No local product import or pytest was run.

```text
env -u PYTHONPATH python -u /home/runner/work/_temp/core-path-qa-47201300617-1/run_focused.py

pytest.main(['-q', '--strict-markers', 'python/deepviz/tests/test_v1_core_path_message.py', '--basetemp', '/home/runner/work/_temp/core-path-pytest-gf57_51s', '-p', 'no:cacheprovider', '-o', 'xfail_strict=true', '--junitxml=/home/runner/work/_temp/core-path-qa-47201300617-1/junit.xml'])
```

- Actual unchanged fixed module: **34 passed in 0.08s**, pytest exit **0**; JUnit contains **34 unique intended-module cases, 0 failures, 0 errors, 0 skipped, 0 xfails**.
- Case groups from actual names, independently matched to the unchanged source AST: existing-file path strings **25**; relative/missing path strings **4**; content-string compatibility **4**; explicit `Path` reading **1**. Complete names are in `case-names.txt` and the original `junit.xml`/`junit-summary.json`.
- Harness UTC interval: `2026-12-03T20:56:57.868850+00:00`–`2026-12-03T20:56:58.482141+00:00`, elapsed `0.6133172450000046` seconds. Run UTC interval: `20:56:34Z`–`20:57:01Z` on December 3, 2026 (December 4 local work date).
- Both package and normalizer/callable resolved beneath `/home/runner/work/deepviz-agent-toolkit/deepviz-agent-toolkit/python/deepviz/src/`; exact paths and committed-file SHA-256 values are in `provenance.json`.
- The actual representative `normalize(r"C:\data\q1,q2.csv", ChartSpec(kind="table"))` raised `ValueError` with this message:

```text
Data strings are parsed as content, never read as file paths, and this one looks like a file path. Pass pathlib.Path("...") in Python, or {"file": "..."} (a file inside data_dir) in tools, MCP and the CLI.
```

## Proof files and boundaries

- `provenance.json`, `stdout.txt`, `junit.xml`, `junit-summary.json`, and the three `*-sha.txt` files are byte-for-byte artifact copies.
- `raw-artifact.zip` preserves the entire original artifact, including the executed harness and remote install log; `raw-file-manifest.json` hashes its extracted files.
- `artifact-metadata.json`, `download-integrity.json`, `remote-run.json`, `artifact-verification.json`, `case-names.txt`, and `static-checks.json` record bounded non-secret transport/inspection/static proof. Raw downloaded evidence was not edited. A bounded credential-pattern scan found no matches; it is not a complete secret audit.
- Local checks only: Git ancestry/diff, YAML structure, four Bash syntax blocks, two embedded Python AST blocks, nine synthetic SHA controls (two accepted/seven rejected), nine synthetic JUnit controls (one accepted/eight rejected), and stdlib/source-AST artifact inspection. Static gate first failed because the workflow did not exist, then passed after implementation.
- SHA negatives: uppercase, short, long, non-hex, empty, newline, shell-substitution text. JUnit negatives: failure, error, skip, xfail, 33 cases, 35 cases, wrong module, duplicate identity.
- Existing full action pins, Python 3.12 pip-cache configuration, repository `.[dev]` dependencies and 14-day retention are reused unchanged. Single read-only job, `contents: read`, checkout credentials not persisted, no secret/OIDC/write permission or generic command/test/matrix input.
- Local product/tests/install/build/browser/scale, actionlint (not installed), live remote negative/failure injection, later merged-main dispatch and full/final release acceptance: **NOT RUN**. No settings, secrets, permissions, product branch, test or dependency edits; no child agents or shared pushes.

## One later approved dispatch — instructions only, not performed

After independent workflow approval and LEAD selection of one exact merged-main 40-lowercase-hex SHA, run the following once using existing authentication. Keep executable workflow bytes identical; only the sole input changes.

```powershell
$sourceSha = '<LEAD-approved exact merged-main SHA>'
if ($sourceSha -cnotmatch '^[0-9a-f]{40}$') { throw 'Exact lowercase SHA required' }
gh workflow run 440125244 --repo sandeshbagmare/deepviz-agent-toolkit --ref evidence/q2-core-path-20261204 -f "source_sha=$sourceSha"
```

Inspect the resulting new run and its own JUnit/source/workflow provenance. Do not reuse this candidate result as merged-main proof, retry unchanged failures, edit executable code to change the source SHA, or change repository settings if dispatch is unavailable. The later dispatch mechanism has not been exercised by this task.
