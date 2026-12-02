# PR #153 static-table visual evidence

Exact comparison: base `89201b26d48fc1a8501d1068dfdc905b897929c4` -> PR head `7b6068ad11e10eb17167b7a0b869a521a9389acd`.
Fixtures use 2,000 source rows. Matplotlib PNGs and Vega SVGs are copied byte-for-byte from those exact-source renderer outputs.
The six Vega browser PNGs are full-size Chromium 159.0.8154.6 screenshots from the existing offline scorecard harness; they show the SVG in its generated static-image HTML companion. The standalone `.svg` siblings are the exact Vega renderer output.
Baseline Vega produced no image: all six case/theme attempts failed before output with the recorded `RangeError: Maximum call stack size exceeded` converter failure. No before image was manufactured.
Full rubric scores and local capture logs are in the Q1S-SOL-4 report/out folder. The screenshot read was static-image-ready with zero browser errors/failed requests.

## Files
- `base/matplotlib/many-900x520-light.png` (6528 bytes)
- `head/matplotlib/many-900x520-light.png` (49290 bytes)
- `base/matplotlib/many-900x520-dark.png` (7270 bytes)
- `head/matplotlib/many-900x520-dark.png` (47757 bytes)
- `base/matplotlib/many-240x300-light.png` (4218 bytes)
- `head/matplotlib/many-240x300-light.png` (21297 bytes)
- `base/matplotlib/many-240x300-dark.png` (4785 bytes)
- `head/matplotlib/many-240x300-dark.png` (20082 bytes)
- `base/matplotlib/long-title-240x300-light.png` (16710 bytes)
- `head/matplotlib/long-title-240x300-light.png` (25600 bytes)
- `base/matplotlib/long-title-240x300-dark.png` (16121 bytes)
- `head/matplotlib/long-title-240x300-dark.png` (23621 bytes)
- `head/vega/many-900x520-light.svg` (18298 bytes)
- `head/vega-browser/many-900x520-light.png` (37503 bytes)
- `head/vega/many-900x520-dark.svg` (18298 bytes)
- `head/vega-browser/many-900x520-dark.png` (36715 bytes)
- `head/vega/many-240x300-light.svg` (10239 bytes)
- `head/vega-browser/many-240x300-light.png` (21894 bytes)
- `head/vega/many-240x300-dark.svg` (10239 bytes)
- `head/vega-browser/many-240x300-dark.png` (21137 bytes)
- `head/vega/long-title-240x300-light.svg` (7780 bytes)
- `head/vega-browser/long-title-240x300-light.png` (54750 bytes)
- `head/vega/long-title-240x300-dark.svg` (7780 bytes)
- `head/vega-browser/long-title-240x300-dark.png` (52698 bytes)
