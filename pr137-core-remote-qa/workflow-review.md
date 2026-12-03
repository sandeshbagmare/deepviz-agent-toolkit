### Spec Compliance

- **Workflow spec compliance: PASS.** The complete two-commit change implements the narrow SHA-only remote QA utility and its bounded proof publication. No missing, extra or misunderstood requirement was found in the reviewed implementation and available saved evidence. This is a task-scoped review, not a product-code, merge or release approval.
- **Task code quality: APPROVE.** Findings: **Critical 0 / Important 0 / Minor 0**.
- **Observed candidate evidence: PASS, 34 cases.** Independently inspected the already-downloaded original archive, actual JUnit nodes, executed harness, provenance, stdout and installation log. No product execution or test rerun was performed by this reviewer.
- **Not performed or established:** later merged-main dispatch/execution, final-main acceptance, full-release acceptance or delivery. The cannot-verify items below remain separate from both review verdicts.

### Exact review inputs and identities

Review date: December 4, 2026. Requirements were read before the implementer report and complete supplied diff. Paths below are relative to `C:/Users/bagma/dv-v1/repo/` unless an absolute path is given.

| Input or identity | Exact value |
| --- | --- |
| Review scope/permissions | `.superpowers/sdd/2026-12-02-deepviz-v1-release-orchestration/task-3-core-remote-qa-review-brief.md:1-36` |
| Requirements | `.superpowers/sdd/2026-12-02-deepviz-v1-release-orchestration/task-3-core-remote-qa-brief.md:1-42`, including binding global constraints at lines 29-38 |
| Completed report, treated as claims rather than a verdict | `.superpowers/sdd/2026-12-02-deepviz-v1-release-orchestration/task-3-core-remote-qa-report.md:1-162` |
| Full immutable diff, read once | `.superpowers/sdd/2026-12-02-deepviz-v1-release-orchestration/review-580e101..de6ff42.diff:1-987` |
| Required reviewer template | `C:/Users/bagma/.agents/skills/subagent-driven-development/task-reviewer-prompt.md:1-207` |
| BASE | `580e1010696bccbafdf9f6b70af5d3bd352ed24d` |
| Executable workflow commit | `2fbf5fe672d827a89a75ace945ca3675aa5c72e1` |
| Evidence HEAD | `de6ff42351309b1aa43ad104e0cbc08b87b07734` |
| Orphan root, no parent | `ec5182ddd0585b0e0ff4c3f62b1751c844528864` |
| Pinned main used for action/config comparison | `b1fbe64272edea3b8dc95e4ae63f5e27559d786b` |
| Requested and observed product candidate, PR #137 | `57e89167cc7e8a81e99dfe628b6e149f070e9b5f` |
| Owned evidence branch | `evidence/q2-core-path-20261204` |
| Reported owned worktree | `C:/Users/bagma/dv-v1/wt/Q2-core-path-remote-20261204` |
| Reported non-author execution session | `Q2-CORE-REMOTE-QA`, `ses_dc254fc9effeDoVDHWPiBhDN4I` |
| Workflow / run / attempt / job | `440125244` / `47201300617` / `1` / `144593365431` |
| Artifact | `15771932186`, `core-path-focused-qa-47201300617-1`, 9,255 bytes |
| Original archive | `C:/Users/bagma/dv-v1/out/Q2-core-path-remote-20261204/raw-artifact.zip` |
| Original extracted evidence | `C:/Users/bagma/dv-v1/out/Q2-core-path-remote-20261204/downloaded/` |
| ZIP SHA-256, independently recomputed | `c47f12942d3f5e2c60cc4d72a5ce9691ed015fe0e7a265f2f2ea914a57d9ebea` |

### Strengths

- **Small, isolated execution surface.** One 15-minute job has one source-SHA input, a fixed test module and no command, package, test-path or matrix input. Both the exact own-branch push filter and workflow-path filter are present, with an additional own-ref job guard. Evidence-only publication cannot match the workflow path. References: `.github/workflows/core-path-focused-qa.yml:3-24,79,130-132`; supplied diff lines 4-25 identify only the new workflow and 16 new proof files.
- **Input is data, not shell code.** The source input enters an environment variable, is quoted and rejected unless it is exactly 40 lowercase hexadecimal characters before checkout. Shell bodies do not interpolate untrusted GitHub expressions. There is no fallback from an invalid dispatch value to a different product source. References: `.github/workflows/core-path-focused-qa.yml:24,31-47`.
- **Restricted credentials and unchanged approved setup.** `contents: read`, `persist-credentials: false`, full action SHA pins and no secret/OIDC/write permission are explicit. Checkout/setup/upload pins, Python 3.12 pip-cache settings and 14-day retention match the pinned main workflow. Installation is only the repository's existing `.[dev]`, without a tooling/dependency edit or Node/browser setup. References: `.github/workflows/core-path-focused-qa.yml:15-16,44-59,180-187`; pinned-main `.github/workflows/python-release.yml:104-112,289-298,327-335`; original `downloaded/install.txt:1-39,215-223`.
- **Actual execution is bound to source.** Both shell and harness compare Git HEAD with the requested SHA. Package, normalizer module and normalize callable paths must resolve inside the checkout's source directory. Fixed module/normalizer/package file bytes are compared to the selected Git objects. The representative call, imports and real `pytest.main` invocation share one process; pytest is not replaced by a smoke probe. References: `.github/workflows/core-path-focused-qa.yml:57-59,94-142`; original `downloaded/provenance.json:2-44`; candidate `python/deepviz/tests/test_v1_core_path_message.py:14-44`.
- **Failure stays failure while evidence survives.** `set -euo pipefail` protects both pip/tee and Python/tee pipelines; the harness writes provenance in `finally` and exits with the actual pytest code. No `continue-on-error` or success-masking command follows it. JUnit verification and artifact upload both use `always()`. Pre-test exceptions still fail the harness and preserve the available traceback/provenance; missing/malformed JUnit fails verification rather than inventing counts. References: `.github/workflows/core-path-focused-qa.yml:56-59,63,137-150,174-187`.
- **JUnit acceptance examines real nodes.** The validator requires exactly 34 unique nonempty `(classname, name)` identities from the intended module, and rejects failure, error and skipped nodes anywhere in the XML. Expected xfails are rejected as skips, and `xfail_strict=true` rejects ordinary unexpected passes. The fixed source module has no overriding xfail markers. References: `.github/workflows/core-path-focused-qa.yml:130-132,157-178`; candidate `python/deepviz/tests/test_v1_core_path_message.py:1-44`; original `downloaded/junit.xml:1`.
- **Publication distinguishes all three SHAs.** Product source, executable workflow and containing evidence commit are not conflated. The README and saved comment explicitly say independent review was pending and do not claim merged-main delivery. References: `pr137-core-path/README.md:3-13,43-55`; `pr137-core-path/provenance.json:2-5,12`; saved `comment-result.json:2-5` under the task output directory.

### Independent checks and actual saved evidence

Only read-only stdlib inspection and read-only Git object/ancestry queries were used. The supplied diff remained the source view for changed text; it was not re-extracted. No author helper, YAML/embedded-harness AST check, Bash syntax check or synthetic SHA/JUnit control was rerun.

1. **Scope/ancestry risk.** Read commit headers for BASE, workflow commit, evidence HEAD and orphan root. Confirmed the sole-parent chain `root -> BASE -> workflow -> evidence`; the root has no parent. `git rev-list --max-parents=0 BASE` returned only the named root; `git merge-base evidence-HEAD pinned-main` returned exit 1 with no merge base. The supplied full diff contains additions only, with no inherited-file modification, deletion or product/dependency change. References: supplied diff lines 1-25; `pr137-core-path/README.md:6-9`. No branch/ref/index/worktree mutation was made.
2. **Changed-code/proof identity risk.** Reconstructed the added workflow text from the supplied diff and computed SHA-256 `ed21c186306e9ae2f18eab33f4c266e0740a28e02fe8ade6f490daa278aa7685`. Both workflow/evidence commits resolve its path to the same Git blob, `912510c925c569c208bdf35b7a8f0cab3ac31eef`. Extracted the embedded harness as text, without executing it: it matches the archive's 3,634-byte `run_focused.py` exactly, SHA-256 `12ecdb3197e003f20b5849945bc96277c99a634806bd0157de03372a250d9673`. References: workflow lines 64-143; `pr137-core-path/static-checks.json:2`; `pr137-core-path/raw-file-manifest.json:26-29`.
3. **Archive/copy integrity risk.** Recomputed the original ZIP's 9,255-byte length and SHA-256. It agrees with the review brief and saved API artifact metadata, not merely the author's verification flag. Read all nine ZIP members in memory; each equals its existing extracted original and its raw-file-manifest size/hash. Calculated Git blob object identities for all 15 published proof copies other than README; each equals the corresponding object at evidence HEAD, including the raw ZIP. No archive was redownloaded or extracted to disk. References: `pr137-core-path/artifact-metadata.json:2-10`; `pr137-core-path/raw-file-manifest.json:1-38`.
4. **Actual test identity risk.** Parsed the original archive's JUnit independently, rather than trusting suite totals or `valid: true`. Observed **34 nodes / 34 unique identities**, all class `python.deepviz.tests.test_v1_core_path_message`, **0 failures / 0 errors / 0 skipped / no xfail XML marker**. Compared the entire ordered name list with the cases derived by reading the pinned module's literal parameters: **25 existing-file-path + 4 relative/missing-path + 4 content compatibility + 1 explicit-Path**. Every name and order matches; the saved JUnit summary's case attributes also match the actual nodes. JUnit SHA-256 is `736e21cf148f73b7e62224a54beb1a4e3c67839a650760dc34b84c9861a94501`. References: original `downloaded/junit.xml:1`; candidate test module lines 14-44; `pr137-core-path/case-names.txt:1-34`.
5. **Product/source-binding risk.** Independently hashed the three pinned candidate Git objects and compared them with actual archive provenance. All agree: test module `86c932a9e2685f7e9ccf68e16502ce3a15be18b097172bc677001b909e1db525`; normalizer `a28dc4f4a5059e4fcc84c3ca175d9f0271140d1555af050e00413fd568514026`; package initializer `89d498b1cd1443f55601224513f39b93af5b44de5748fc959555d9fbd1dab690`. Original requested/product SHA text files both contain the candidate; workflow SHA text contains the executable workflow commit. References: original `downloaded/provenance.json:2-22`; the three original SHA files, line 1 each. Connected source was inspected only for this utility's test/provenance contract, not to replace the separate CORE product review.
6. **Pinned setup/config risk.** Read the pinned main Python workflow and dependency/pytest configuration for the exact reused action/setup definitions and focused-module behavior. Candidate `pyproject.toml` bytes equal pinned main. No pytest configuration was found in that file that changes the fixed case selection. The pinned test imports the actual `deepviz.normalize.normalize`; its assertions exercise real behavior. The normalizer path guard's message agrees with the representative evidence. References: pinned-main workflow lines 104-112,289-298,327-335; candidate test module lines 6-8,14-44; candidate `python/deepviz/src/deepviz/normalize.py:395-402`.
7. **Actual outcome/noise risk.** Read all 223 lines of the original install log and the actual stdout. Installation completed successfully; neither log contains a warning/error diagnostic or pytest warning summary. Stdout ends **`34 passed in 0.08s`**; final provenance records pytest exit **0**. Its preliminary stdout JSON has `pytest_exit_code: null` because it is printed before pytest; the final saved provenance correctly supplies the result. References: original `downloaded/install.txt:215-223`; original `downloaded/stdout.txt:1-45`; original `downloaded/provenance.json:11,41-44`.
8. **Publication/duplicate-run evidence risk.** Saved run metadata identifies push/attempt 1 at the executable workflow commit, one successful job and successful validation/upload steps. The saved post-publication snapshot records exactly one total own-branch run after the evidence-only push, active registry ID `440125244` and unchanged PR candidate/base. Independently parsed the saved comment body: it equals the local draft and includes the candidate/commands, local NOT RUN and pending-review limitations. This is inspection of saved API evidence, not a claim to a fresh repository API query. References: `pr137-core-path/remote-run.json:2-25,59-88`; output `final-publication-verification.json:3-23`; output `comment-result.json:2-5`.

The actual command recorded in original `downloaded/provenance.json:9,28-41` is:

```text
env -u PYTHONPATH python -u /home/runner/work/_temp/core-path-qa-47201300617-1/run_focused.py
pytest.main(['-q', '--strict-markers', 'python/deepviz/tests/test_v1_core_path_message.py', '--basetemp', '/home/runner/work/_temp/core-path-pytest-gf57_51s', '-p', 'no:cacheprovider', '-o', 'xfail_strict=true', '--junitxml=/home/runner/work/_temp/core-path-qa-47201300617-1/junit.xml'])
```

Actual Python was **3.12.16**, with imports and pytest in **PID 2418**. Package path was `/home/runner/work/deepviz-agent-toolkit/deepviz-agent-toolkit/python/deepviz/src/deepviz/__init__.py`; both normalizer and callable paths were the adjacent `normalize.py`. Harness interval was **2026-12-03T20:56:57.868850+00:00–2026-12-03T20:56:58.482141+00:00**, elapsed **0.6133172450000046 seconds**. Saved run interval was **December 3, 2026, 20:56:34Z–20:57:01Z**; the December 4 task date is the local work date, not a different execution. References: original provenance lines 7-19,41-44; `pr137-core-path/remote-run.json:12-14`.

The representative input was actually `C:\data\q1,q2.csv`; actual exception type was **ValueError** and its message names both `pathlib.Path("...")` and `{"file": "..."}`. This was followed by the full test module, not counted as one of its 34 cases. References: original `downloaded/stdout.txt:1,24-45`; original `downloaded/provenance.json:23-40`.

### Later source-SHA dispatch assessment

- **Code review:** Only `source_sha` changes. Dispatch on the exact own evidence branch selects `inputs.source_sha`, retains pre-checkout validation, checks out the product SHA, and records the then-workflow SHA independently. Fixed pytest/JUnit/security behavior is unchanged. Dispatching on another ref would skip this job; the provided instructions correctly select the owned evidence branch. References: `.github/workflows/core-path-focused-qa.yml:7-25,31-59,79-178`; `pr137-core-path/README.md:45-55`.
- **Named platform risk checked read-only:** Current official GitHub Docs, *Events that trigger workflows*, `workflow_dispatch` section, explicitly describes API/CLI dispatch to a branch/tag after a workflow has already run. The observed initial push run satisfies that registration prerequisite; absence from default-branch UI alone is not a justified blocking finding here. Documentation is not a live dispatch test. Source, retrieved December 4, 2026: `https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch` (retrieved text lines 1214-1231).
- **Future result remains unknown.** No later dispatch was performed, and this review does not infer one succeeded. Controller/LEAD must select the approved exact merged-main source SHA, retain the reviewed workflow bytes, dispatch once with existing authorized credentials, and inspect that new run's own source/command/case/provenance/artifact evidence. Do not merge the orphan evidence branch into product or change settings to manufacture availability. References: requirements brief lines 9,14-21,31-37; implementer report lines 148-162.

### Cannot verify / explicit limits

- **Not verified by live execution:** failure-path upload behavior under a forced remote failure, actionlint, or an actual later merged-main dispatch. Failure propagation/upload were reviewed statically; original synthetic-check results were inspected in the diff but not rerun. These are disclosed coverage limits, not observed defects or waived requirements. References: workflow lines 56-59,137-187; implementer report lines 65-79,148-162.
- **Not independently observable from saved repository artifacts:** the historical operator's session independence/seat/claim administration, exact count of historical downloads, every historical command or absence of unrelated outside-the-diff actions. Non-author session and claim are supplied task context and saved report/comment statements; one saved archive does not prove it was downloaded only once. No contradictory evidence was found. References: requirements brief lines 3,13-14,25-27; implementer report lines 5,11-27,139-146; saved comment result line 5.
- **Snapshots, not a live repository audit:** current remote branch/workflow/PR/comment/settings state and continued remote artifact availability were not re-queried. Saved registry/run/comment records were examined and locally bound to committed proof, but no new GitHub run, comment, approval or repository API mutation was made. The saved post-publication run count is not an independently polled current count. References: output `final-publication-verification.json:3-23`; artifact metadata lines 6-10.
- **No local product/package imports, pytest, install, build, render, browser, scale or full suite.** No synthetic tests, Bash/YAML/embedded-Python AST checks, product harness execution, child agents, process kills or memory polling were performed. Existing test results were inspected, not regenerated. This follows the review's explicit permissions and does not turn earlier admission refusals into passes/skips/failures. References: review brief lines 3,19,34-36; requirements brief lines 8,25-26.
- **No final-main/release conclusion.** The candidate's 34-case result is not a merged-main run or full-matrix proof. This task cannot verify resolution of all 16 release issues, unrelated visual/output gates, final-main CI/non-author testing or delivery. Nothing in the reviewed additions changes those requirements, waives an issue or authorizes removal of the merge stop, automatic merging or publication. References: review brief lines 23-31; requirements brief lines 29-38; `pr137-core-path/README.md:3,43-55`.
- **No comprehensive security audit.** Inspected the bounded proof payload/logs and workflow permissions; did not audit every transitive dependency, external action implementation, repository setting or possible secret pattern. Existing full action pins were compared, not upgraded. References: workflow lines 15-16,44-59,180-187; `pr137-core-path/README.md:35-43`.

### Issues

#### Critical (Must Fix)

None. **0 findings.**

#### Important (Should Fix)

None. **0 findings.**

#### Minor (Nice to Have)

None. **0 findings.**

### Assessment

**Workflow spec compliance: PASS. Task quality: APPROVE.**

The reviewed workflow is narrow, validates its only input before checkout, binds the actual same-process test execution to pinned source, validates actual JUnit nodes and preserves nonzero outcomes with available evidence. Independent parsing/hash comparisons support the observed candidate's 34-case success; they do not establish the unperformed merged-main execution or final release acceptance. No implementation/source/evidence file was edited; this report is the only intentional review write.
