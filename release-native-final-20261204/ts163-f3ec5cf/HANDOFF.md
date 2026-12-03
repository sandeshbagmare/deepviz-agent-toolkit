# TS #163 exact-source native capture handoff — no author visual sign-off

Product source: `f3ec5cf245a7a8c60b274eb955468a4e1793e731` (visual round 3/5).
Executed workflow: `55f1b952af4a658f9a3cad489bfc8399f7b45a03`.
Final scoped workflow code: `d5a083f23dbdbb02f1e76299ce9d1a2ec7954029`.
The final code differs from the executed code only by an explicit hard HOLD for
R1's rejected candidate; the TS workflow is byte-identical.

Run `47215164634`, job `144642641264`, artifact `15778447161`: SUCCESS.
One meaningful TS run. Two earlier zero-job workflow-validation failures are
preserved in `validation-failures.json`; they produced no captures/artifacts.
The correction was a changed workflow, not an unchanged-source manual rerun.

## Evidence and integrity

- `original-artifact.zip`: the original uploaded archive, downloaded exactly once;
  API digest/size verified before path/type/size-bounded extraction.
- `artifact-api.json`, `archive-verification.json`, `run-receipt.json`: archive,
  upload and execution identities.
- `raw/`: all 55 original artifact members, unmodified. This includes 12 PNGs,
  original native SVGs, public-renderer HTML/artifacts/specs/records, fixture data,
  source/import/runtime/package receipts and the executed capture wrapper.
- `raw-file-hashes.json`: SHA-256 and bytes for every original member.
- `summary.json`: all 12 cases, PNG dimensions/bytes/hashes and old-to-new mapping.
- `additional-verification.json`: exact Git-source byte comparisons, package hash,
  actual text/grid/title/disclosure/bounds/expansion telemetry and command receipts.
- `workflow-job.log.gz`: lossless retained hosted CLI log, not a local execution log.
  `log-integrity.json` records its original bytes/hash and verified round-trip;
  original trailing whitespace was preserved, not normalized to satisfy lint.

The actual packed public package is materialized by the unchanged package helper
(NOT a clean install), and imported by its public package name. All six imported
module hashes match this source's built dist. All original fixture records/order,
titles and pinned runtime hashes are retained. The four explicit-mapping controls
are new, not falsely assigned historical images.

The requested chart sizes are 900×520 / 240×520; browser viewports and PNGs are
940×900 / 280×900. Native per-facet widths and actual SVG boxes are separately
recorded; do not call a 940px screenshot a 900px viewport. Original raw PNGs have
not been cropped, rescaled or recompressed. All meet the numeric README limits;
none is approved for README use before independent inspection.

Loopback HTTP serves the exact pinned local Vega assets and blocks non-loopback
requests, matching original Q1 routing. This does NOT certify production CDN/SRI
behavior. Readiness, all console/page/request/response records, overflow, native
density/data checks and actual expanded full-table content are recorded.

## Independent Q1/controller gate

Open **each** `raw/shots/*.png`, use the original ten criteria with >=16/20 and no
zero, and record independent source-bound results. DOC has assigned no scores,
performed no visual sign-off and changed no rubric/README/gallery/scorecard.
The inferred/single eight map to the same filenames at old evidence commit
`3fd8b726968ae152f39be771b7d7c889b5d657af` / old product `8e8bd844...`.
The explicit four are controls. Full case mapping is in `summary.json`.

R1 #164: **NOT RUN / HOLD**. Source `2405317762a1ad3f658fd4e6cadfaf98e8d06257`
failed fresh independent review (two Important temporal-axis findings). Its
prepared bounded 20-case layout is hard-stopped; no R1 source is now authorized.
Only a new explicit LEAD scoped source/review admission can change that. No future
head is followed or inferred acceptable from CI. This TS capture is not evidence
for newer CORE main, a final candidate/main SHA, delivery, merge or publication.
