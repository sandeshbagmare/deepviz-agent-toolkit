## Summary

Describe the change and its limits. Do not claim checks that were not run.

## Linked issues

Link the real repository issues this addresses using their full GitHub issue URLs.
Explain the mapping; do not auto-close issues until their acceptance evidence is present.

## Rendered output

Embed an actual image with `![description](https://...)`. Include the input/spec,
renderer, source commit, and links to SVG/HTML/browser artifacts where relevant.
For infrastructure-only changes, explain the scope and attach a representative
verification run/output; discuss any justified image exception with maintainers.

## Correctness explanation

Explain why the observed marks, values, labels, axes, aggregation, and themes are
correct. Describe lossy reduction and any missing optional/browser checks explicitly.

## Verification commands and results

Record exact commands, source commit, pass/fail/skip counts, environment, elapsed
time, and memory methodology for scale results. A file upload is not a visual test.

## Independent evidence

Review policy D-001 (`docs/release/decisions.md`): every PR gets one independent
reviewer report on its current head (reviewer-1). A PR that changes rendered output
also gets a visual QA sign-off with scorecard rows (tester-1). For any other PR, the
reviewer's test rerun plus release QA's check on `main` after the merge fill the
tester role, and tester-1 is `n/a (D-001)`. Fill each used row with the agent/session
ID, the report URL and the full 40-character head SHA the report covers; write
`pending` until the report exists, and mark unused rows `n/a (D-001)`. These reports
are not GitHub human approvals. Never invent signoffs.

| Role | Agent/session ID | Report URL | Tested commit (40 hex) |
| --- | --- | --- | --- |
| reviewer-1 | pending | pending | pending |
| reviewer-2 | n/a (D-001) | n/a (D-001) | n/a (D-001) |
| tester-1 | pending | pending | pending |
| tester-2 | n/a (D-001) | n/a (D-001) | n/a (D-001) |

## Checklist

- [ ] Linked real issues and explained the implemented acceptance criteria.
- [ ] Included an actual rendered image (or, without rendered output, a representative verification run) and a correctness explanation.
- [ ] Verified Python/TypeScript schema agreement after contract changes.
- [ ] Ran lint, types, unit, integration, visual and relevant scale/package checks.
- [ ] Recorded failures, skips and unsupported optional environments honestly.
- [ ] One independent reviewer report covers the current head SHA (D-001).
- [ ] Rendered output changed: a visual QA sign-off with scorecard rows covers the current head SHA; otherwise tester-1 is `n/a (D-001)`.
- [ ] Did not commit tokens, unsafe executable specs, or unrelated user artifacts.

The label-gated evidence check (`evidence-required` label, `scripts/verify_evidence.py`)
is suspended for 1.0.0: no workflow on `main` runs it, and the script still expects
four distinct filled rows, so do not add the label. Merges follow D-001.
