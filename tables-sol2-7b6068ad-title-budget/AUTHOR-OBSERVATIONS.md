# REV63 P1 follow-up — author image inspection at7b6068ad11e10eb17167b7a0b869a521a9389acd

Opened actual four-image full-size sheet (900+240px columns,light/dark rows),with no rescaling. Native PNGs come from the public-render manifest's actual Vega payload;no hand-drawn chart and no Chromium run.

- Narrow240x300/light:all six title lines visible above the header;svc-0000..0006 are complete,112.4/0.0012 stay whole and separated;mandatory Showing7of2,000rows footer fully visible. Title/header/rows/footer remain inside image. No clipped last row.
- Narrow240x300/dark:same seven complete rows and six title lines;light text readable on dark surface;full disclosure visible with margins. Geometry includes image origin:footer y257..268,not old316.25..327.25. No out-of-viewport text.
- Standard900x520/light:all22 preview rows svc-0000..0021 and footer visible;whole numeric cells/title unaffected. The change did not squeeze text or produce a large ordinal sort domain.
- Standard900x520/dark:same22rows,clear title/header/numbers/footer on dark surface. Bounds check reports no outside text for any of the four cases.

Each actual public render used2000rows and retained all2000manifest records;warning matches visible footer. Shared-process public render seconds:1.814(narrow light),0.685(900light),0.689(narrow dark),0.548(900dark). These are not cold timings or browser tests.

Faithful light/dark test RED at9693c5cf:2failed/15deselected/3.37s. Newhead table+unchanged Vega suite GREEN:53passed/22.55s,exit0. Ruff/whitespace clean. No xfail/assertion weakening/shared-sort edit. Fresh independent review and visual sign-off pending;REV63's earlier REQUEST CHANGES is retained,not approval.
