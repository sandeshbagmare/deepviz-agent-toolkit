# R1 #164 authorized exact-source native capture — no author visual sign-off

**Status:** capture complete; independent Q1/source-workflow review still pending.

- Product source: `8be68c1d658f1adbe947bd219e6620778a524c60` (PR #164 visual round 2/5).
- Executed workflow/evidence commit: `1ca1f36f6385052eca43b7aec8929e356727cd4d`; base `3b762906e3ecff027e45c8e4a4dc810b33d667f5`.
- Run [47228573794](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47228573794);
  job [144689294422](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47228573794/job/144689294422);
  artifact `15784986919`.
- One controlled run: 20/20 expected original cases, all status `ok`; no failed case,
  console error, page error, failed request, unsuccessful HTTP response or render error.
- Archive downloaded once; `1299896` bytes and SHA-256 `894b5d9fc21b85967a2972578a59cea6140745894ddbc76c83dcda933db5140f`
  match the Actions API before safe path/type/size/CRC-checked extraction. `111`
  unmodified artifact files have per-file byte/hash entries.
- Durable evidence commit is to the own never-merged branch only. No source/product,
  fixture, HTML/style, tests, scorecard, README, gallery, rubric, dependency or TS file changed.

## Independent handoff

Q1 must review the full `3b762906e3ecff027e45c8e4a4dc810b33d667f5..1ca1f36f6385052eca43b7aec8929e356727cd4d` workflow change, the exact pinned/source and
fixture/data/package/browser provenance, preserved failures, and open every
`summary.json` image. Apply all original criteria, **>=16/20 and no zero**. DOC
assigned no score and gives no visual sign-off. Historical pre-fix FAILs remain intact.
Numerical README dimensions/bytes are eligibility only; no screenshot is approved.

## Limits and NOT RUN

- Visible browser horizontal overflow and the live expanded-row count are not emitted
  separately by the frozen observer. Expanded layout overflow is retained; original
  serialized HTML has been independently inspected for all retained rows. Missing
  live telemetry is not recorded as zero.
- Matplotlib does not emit a native numeric artist specification; actual manifest,
  original records, public PNG and SVG are preserved. Vega native spec/data and SVG
  are preserved. PNG screenshots are viewport captures, not requested chart widths.
- The workflow used hosted Python 3.12, Matplotlib 3.11.2, vl-convert 1.9.0.post1,
  Playwright 1.65.2, Chromium 159.0.8154.6, existing editable package/tooling and
  existing offline static SVG routing. This is not clean-install, CDN/SRI, DASH,
  current-main, final-main, or release acceptance.
- Local product/import/pytest/Node/build/install/browser/render/scale and image scoring
  were NOT RUN. No memory/process polling/kills/480MB guard change, broad gallery,
  TS/R2 dispatch, child/reviewer spawn, issue/PR/main/settings/merge/release action.

All original TS and R2 evidence and the earlier R1 FAIL images remain unchanged.
The only allowed R1 source is the exact `8be68c1d658f1adbe947bd219e6620778a524c60`; no future head follows.
