# Release-fix Q1 capture follow-up — 2026-12-03

## Outcome

**Capture attempt blocked by the local resource guard. No renders, browser runs, test jobs, or images were created in this follow-up.** At preflight, Windows reported 0.65 GiB free physical RAM; the project guard is 1.5 GiB. Q1 did not start `tests/gallery/scorecard.py render`, browser capture, or any local renderer. The baseline score rows remain unchanged. The Q1 visual verdict for each listed head remains **NO SIGN-OFF** as recorded in the scorecard.

The exact-source reviewer/CI evidence bundles listed below were downloaded/read only. Their `source-sha.txt` values matched the corresponding source SHA. They contain existing general-purpose browser acceptance captures, not new Q1 fixture captures. Test outcomes and generic dashboards are not substituted for the requested changed-case images.

## Per-PR missing capture record

| PR | Exact source SHA | Supplied artifact inspected | Required images still missing |
|---|---|---|---|
| #161 | `b440b017e40664db19a7cf4c721b49170271a1fc` | Python release reviewer run [46933089366](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46933089366); SHA marker matches. Bundle includes generic all-kind, heatmap-paint, hover and count/sum dashboard cases. | G2 funnel with nonzero small values, G2 box medians/outline in light and dark, and grouped multi-series areas with series-to-legend matching, in light/dark at 900×520 and 240×320. |
| #162 | `1fff4f3bc366b886bb195c2e9a3b8cd565dbe8c5` | Python release reviewer run [46933212669](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46933212669); SHA marker matches. Bundle includes generic dashboards and heatmap/hover cases, not the changed Plotly/ECharts presentation cases. | Plotly/ECharts radar, geo and area visuals, plus the narrow ECharts legend/title/axis-spacing case in applicable themes and widths. Duplicate-category rejection is an error path, not a rendered success image. |
| #163 | `8e8bd844f31e55c0b4c78965e1160635b542761d` | Current head differs from `fff1ddd64a512bbe206484b17f7fb0c48cab6429` only in `.github/workflows/npm-foundation.yml`, so the product tree is unchanged. Python run [46932328823](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46932328823) is generic Python output; npm run [46932328655](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46932328655) retains package artifacts, not Q1 violin screenshots. | Current-product TypeScript Vega violin with inferred category and its no-x control. No source-SHA-bound screenshot of either case was found. |
| #164 | `3a0aa735f65b6fd8aa1eb903cd134ca54b80ca1b` | Python release reviewer run [46933338145](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46933338145); SHA marker matches. Bundle includes generic cases, not changed-area or no-x violin screenshots. | Matplotlib and Vega multi-series areas in light/dark and wide/narrow; Vega no-x violin at 900 and 240 px. |
| #165 | `8721afa1d21c137cf4757564c21ac200e0aa9b5f` | Python release run [46874323262](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/46874323262); SHA marker matches. Its ECharts/G2 count/sum dashboards are ordinary light 1200×900 examples, not object-root replay evidence. | Object-root dashboard replay captures across the five Python engines in light/dark at 1280×800 and 1920×1080. |

No sign-off or score changes are claimed. Resume capture only when the coordinator's resource/slot guard permits renderer and browser work; then capture each listed case from its exact source SHA, validate readiness and zero browser/request errors, open the images, and attach per-case provenance.
