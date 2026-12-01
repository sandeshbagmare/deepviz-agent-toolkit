# PR111 D-033 actual boundary comparison

Before:706bac6 (e43eb6c's own fixes cleanly rebased onto main89201b26).
After:f09398ef359bc4bc846b983944abbeca9c81890f. No merged/delivery claim.
Each sheet pairs actual full-page screenshots BEFORE(left)/AFTER(right), unscaled.
1000x1000 remains a native heatmap with no fallback note.1001x1001 and2000x2000
use4px square scatter markers over observed cells; page warnings name the grid
dimensions, full cell count, million-cell threshold and non-empty-cell fallback.
640/240px and light/dark1001 cases included. No dense matrix is constructed above
the cap. Native payload tests verify every coordinate and color value, including
zero and negative values, and keep serialized size below150KB.

Opened1000/2000/light640/dark640/dark240 comparisons: observed diagonal now visibly
uses markers above the cap;1000 is unchanged. Markers overlap at this density,
which is a disclosed approximation, not a native rectangular-grid claim.
Inherited duplicate/clipped narrow titles and dark low-ramp contrast remain
separate shell/token work. All12 captures fulfilled readiness without errors.
Boundary tests:3 failed/3 passed before;129 passed focused after. Wider Plotly/
render/R27 check412 passed/8 skipped/962 deselected (browser-1 reserved).
Author evidence is not independent review or visual sign-off.

Agent: R2-SOL ses_dcd9148bdffewkeCOhTkrZqLR1
