"""Q1S rubric scores for PR #94 (before = main 3cf81b69, after = head 4dd6d1eb).

Non-palette criteria are identical before and after (pixel diff: only palette pixels change). They start
from Q1's baseline rows (origin/v1/q1/baseline ef5aad73, same engine, kind and theme) and are overridden
where the Q1S fixtures (6 series, 6 slices, 8 tiles) look different in the Q1S screenshots.
Palette (criterion 8): 2 = new PALETTE, every observed pair >= 12.9 CIEDE2000 under protanopia and
deuteranopia, no repeats; 1 = old PALETTE with a redundant cue (dash, marker, hatch or direct labels),
colors repeating after six, or an engine scheme other than PALETTE; 0 = old PALETTE, color is the only
cue, and slots 1/5 (protan 1.3) or 3/4 (deutan 5.6) collide in the pixels.
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(r"C:\Users\bagma\dv-v1\out\Q1S\pr94")
CRITERIA = ("values", "title", "axis titles", "ticks", "legend", "kind essentials", "theme", "palette", "layout",
            "disclosure")
ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")
CASES = {"line6": "line", "bar6": "bar", "pie6": "pie", "treemap8": "treemap"}
q1 = json.loads((OUT / "q1-baseline-subset.json").read_text(encoding="utf-8"))

LEGEND = {("matplotlib", "bar6"): (0, "legend box covers the Q4 Cloud bar at 900x520 and most bars at 240"),
          ("echarts", "bar6"): (1, "legend row overprints the in-chart title; wraps over title and axis name at 240"),
          ("plotly", "bar6"): (1, "6-entry legend takes half the width at 240"),
          ("vega", "bar6"): (1, "bars in each quarter are alphabetical; legend is in source order")}
PALETTE_USERS = {"line6": set(ENGINES), "bar6": set(ENGINES), "pie6": {"matplotlib", "echarts"},
                 "treemap8": {"matplotlib", "echarts"}}


def palette(engine: str, case: str) -> tuple[int, int, str]:
    if engine not in PALETTE_USERS[case]:
        return 1, 1, "engine scheme, not PALETTE; byte-identical before and after"
    if case == "treemap8":
        return 1, 1, "direct labels; CVD collisions fixed, colors still repeat after six (Backup = Compute)"
    if case == "line6" or (case == "bar6" and engine == "matplotlib") or case == "pie6":
        cue = {"line6": "dash and marker", "bar6": "hatch", "pie6": "direct labels"}[case]
        return 1, 2, f"before: {cue} cue only; slots 1/5 protan 1.3, 3/4 deutan 5.6 CIEDE2000"
    return 0, 2, "before: color is the only cue; slots 1/5 protan 1.3, 3/4 deutan 5.6 CIEDE2000"


DASH = {  # values, title, axis, ticks, legend, essentials, theme light/dark, layout, disclosure
    "matplotlib": (2, 1, 1, 1, 0, 1, (2, 2), 1, 1),
    "plotly": (2, 0, 1, 2, 2, 1, (2, 1), 1, 0),
    "vega": (2, 1, 1, 1, 1, 0, (2, 1), 1, 1),
    "echarts": (2, 0, 1, (1, 0), 1, 1, (2, 1), 1, 0),
    "antv": (2, 0, 1, 0, 2, 0, (2, 2), 1, 0),
}

rows = []
for engine in ENGINES:
    for case, kind in CASES.items():
        for theme in ("light", "dark"):
            base = q1[f"{engine}-{kind}-{theme}"]
            scores, notes = list(base["scores"]), dict(base["notes"] or {})
            if (engine, case) in LEGEND:
                scores[4], notes["legend"] = LEGEND[(engine, case)]
            before_p, after_p, note = palette(engine, case)
            notes["palette"] = note
            before, after = scores.copy(), scores.copy()
            before[7], after[7] = before_p, after_p
            rows.append({"case": f"{engine}-{case}-{theme}", "before": before, "after": after, "notes": notes,
                         "defects": base["defects"]})
    for theme in ("light", "dark"):
        v, t, a, ticks, legend, ess, th, lay, dis = DASH[engine]
        ticks = ticks[theme == "dark"] if isinstance(ticks, tuple) else ticks
        before_p = 1 if engine == "matplotlib" else 0
        common = [v, t, a, ticks, legend, ess, th[theme == "dark"], None, lay, dis]
        before, after = common.copy(), common.copy()
        before[7], after[7] = before_p, 1
        rows.append({"case": f"{engine}-dash4-{theme}", "before": before, "after": after,
                     "notes": {"palette": "min over panels: before bar6 color-only collisions (matplotlib hatch: 1); "
                                          "after treemap repeats or pie/treemap engine schemes"},
                     "defects": ["V1", "V2", "V11", "V17"]})

lines = ["| case | " + " | ".join(CRITERIA) + " | total before -> after | bar met after |", "|---" * 12 + "|"]
for row in rows:
    b, a = row["before"], row["after"]
    cells = [f"{x}" if x == y else f"{x}->{y}" for x, y in zip(b, a)]
    ok = min(a) > 0 and sum(a) >= 16
    lines.append(f"| {row['case']} | " + " | ".join(cells) + f" | {sum(b)} -> {sum(a)} | {'yes' if ok else 'no'} |")
lines += ["", "Notes for criteria below 2 (identical before and after unless marked):", ""]
for row in rows:
    low = [f"{CRITERIA[i]}: {row['notes'].get(CRITERIA[i], 'see Q1 baseline')}" for i, s in enumerate(row["after"]) if s < 2]
    lines.append(f"- {row['case']} ({', '.join(row['defects'] or [])}): " + "; ".join(low))
(OUT / "scores.md").write_text(__doc__ + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
(OUT / "scores.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
for row in rows:
    print(row["case"], sum(row["before"]), "->", sum(row["after"]), "zeros after:",
          [CRITERIA[i] for i, s in enumerate(row["after"]) if s == 0])
