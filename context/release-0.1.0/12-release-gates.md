# Release gates

- Default branch: `main`
- Main SHA reconciled: `2c0121e63ad9e8dfd7c9898358489b4a42625e5c`
- Date: 2026-11-29
- Plan version: 1.1 (Wave1 product accepted; this private status checkpoint requires fresh gates)

Current checkpoint (2026-11-29): Wave1 PRODUCT EXIT verified-on-main `2c0121e63ad9e8dfd7c9898358489b4a42625e5c` by root decision492bfc23. Only boundednormalization and narrowSharedChartSpec Y; Arrow/streaming/futureN. Wave2 construction waits STATUS-CHECKPOINT-02 fresh2review+2test/CI/INT/scopedcontext-mainQA; wave1tag notcreated/G1-G4pending.

| Gate | Criteria | Sign-off |
|---|---|---|
| G0 Main green | Current scoped main-green evidence on exact `2c0121e63ad9e8dfd7c9898358489b4a42625e5c`: MAIN focused CI46227098942/1 threeSUCCESS. RM20db8f12 accepts actual-main source557/columnar555 zero-required-skips, base480PASS+75 individually verified Arrow-absence skips, fresh isolated wheel/sdist/Twine and full Ruff/configuredmypy3. Non-author QA16 manual14/14 and public proof https://github.com/sandeshbagmare/deepviz-agent-toolkit/pull/50#issuecomment-7251666106 support root492bfc23 Wave1 PRODUCT EXIT acceptance and bounded-normalization/narrowSharedChartSpec Y. Arrow/streaming/future rows remain N; focused CI has noPyArrow. This private metadata checkpoint still needs its fresh gates; G1-G4 are NOT_PASSED. | CI-01 + QA-01 + RM-01 |
| G1 Waves complete | Every in-scope V1 item merged and verified-on-main; no open S1/S2. | INT-01/02, QA, RM-01 |
| G2 Code freeze | Only release fixes/docs; all excluded work labelled v1.1. | RM-01 + owner |
| G3 RC | `v0.1.0-rc.N`; full regression + clean install with base/`[columnar]`/`[mcp]`/`[agents]`; actual StructuredTool API/flow tests in `[agents]` run with zero skips, plus a separate base-only lazy optional-import control; zero open in-scope S1/S2/P0; every in-scope feature row Y; #28 owner revision publicly recorded and issue superseded; #4 public Python-only scope addendum posted (excluding deferred npm #25 and TS #14/#15), #29 public focused-PR retarget implemented, #22 renderer-linked scale independently replicated, and scoped #4 release roll-up accepted. Issues #14/#15 (TypeScript) and #25 (npm package) remain open but are explicitly deferred to v1.1 and are outside this release gate. | QA lead, TRI-01, CI-01, RM-01 |
| G4 Release | Owner sign-off, release notes merged, `v0.1.0`; remaining branches labeled v1.1 or closed. | Owner + RM-01 + INT-01 |

## Historical G0 capture (2026-11-28, main20eb; not current status)

The following complete row is preserved verbatim from the prior 20eb checkpoint. Its combined-row/Wave1-exit statements describe that dated capture only.

| Gate | Criteria | Sign-off |
|---|---|---|
| G0 Main green | Existing baseline proof refreshed narrowly to20eb and NEW01component mainQA accepted via QA01d511+034/RMccf:407source/405installed zero-required-skips plus scoped exploration/base/URL/visual proof. MAINfocusedCI46158395114/1 threeSUCCESS(noPyArrow). This records scoped mainQA evidence, no new release-gate promotion; combinedrowsN/Wave1exitfalse/G1-G4 unmet. PublicQA proof comment7241852801 recorded; no new release-gate promotion. | CI-01 + QA-01 + RM-01 |

Historical G0 PASS for the existing ChartSpec/source baseline on exact main `b5aa5985a79b41fce86012be2e12a9ac05238e40` for the existing ChartSpec baseline only; see `18-current-state-audit.md`. G1-G4 are not passed. The caller explicitly revised #28 for 0.1.0; TRI-01 posted #4 scope09:36:12Z, closed #28 not_planned09:38:15Z and retargeted #29 at09:41:56Z; #4/#29 remain open for scoped acceptance, not900 completion. The P0 schedule and scope exceptions are in `05-merge-plan.md` and `13-risk-register.md`.

Historical 20eb/PR49 source capture (2026-11-28; superseded by the current 2026-11-29 checkpoint, retained verbatim below):

PLAN-CHANGE-02 prerequisite is COMPLETE through PR47/b5; existing product gates still apply, and held STATUS-CHECKPOINT-01 is not a NEW01 dependency. User policy is binding: no main-to-feature merge commits, no force-push/history rewrite, and no branch deletion. Preserve published #40-46 branches as preparation/source records. After each prerequisite is merged and verified on main, build a fresh UNPUBLISHED current-main branch by true rebase of a private copy or scoped product selection, with zero feature merge commits; publish it once, open only the necessary replacement PR, and map every retained/excluded path and source/keeper SHA before RM may supersede the old PR. No quota/duplicate tickets or PRs, no old-draft promotion, no dropped tests; all fresh exact-head 2+2/CI/dependency and non-author main-QA gates remain.
