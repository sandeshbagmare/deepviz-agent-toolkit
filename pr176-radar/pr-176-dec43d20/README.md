# G2 radar #176: original before/after evidence

Product after source: `dec43d20fa7b035330e6a5e40bfba68fd6efda31`.
Before source: `a04608690d0e3a575029bddf274911d99aa2b1a1` (new regression only; unchanged production/main).

- [Before run](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47729035939): original unchanged narrow body with `--runxfail` fails; new layouts fail for both 240 px themes and pass both 900 px controls.
- [After run](https://github.com/sandeshbagmare/deepviz-agent-toolkit/actions/runs/47732569216): 8 new layout checks and 24 affected native/essentials checks pass, zero failures/errors/skips/xfails; scoped Ruff and mypy pass.
- [Index](index.json) records original file hashes, source/import/runtime provenance, bounds, original category order and polygon radius ratios. Each case retains `chart.html`, `manifest.json`, `radar-bounds.json`, `browser-observations.json`, `chart.png` and `browser.png`.

All images are original bytes without resizing, annotation or compositing. Chart sizes are 240×320 or 900×520; full browser screenshots are 280×900 or 940×900. Every image is smaller than 300 KB. The two wide chart PNGs are byte-identical before and after.

Author opened all four original chart PNGs in each state and all eight original full browser screenshots. Before, Efficiency and Reliability clip on opposite sides at 240 px and radial ticks crowd. After, all six full horizontal names fit and the radial ticks read 0/50/100. Wide output retains six full names and the original radial ticks. These author observations do not substitute for independent source review or Q1 visual sign-off.

No local product imports, tests, builds, installations or browsers were run under the unchanged 1.5 GiB RAM guard. The remote source import is verified in `after/provenance.json`; pinned G2 is 5.4.8 with runtime SHA-256 `7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412`.

This is a never-merged evidence branch. It is not a product or main delivery receipt. Normal PR CI, independent reviewer/Q1 evidence and non-author verification on actual main remain separate gates.
