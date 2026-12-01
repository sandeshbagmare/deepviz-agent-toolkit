import difflib, json, re, sys
from pathlib import Path
sys.path.insert(0, r"C:\Users\bagma\dv-v1\out\Q1S\harness")
from q1s_compare import _norm
q = Path(r"C:\Users\bagma\dv-v1\out\Q1S\q")
runs = {p.name.split("-")[0]: p for p in q.iterdir() if p.is_dir()}
items = {k: {i["id"]: i for i in json.loads((v / "renders.json").read_text(encoding="utf-8"))["items"]} for k, v in runs.items()}
cid = "matplotlib-heatmap-light-spec"
texts = {k: _norm((runs[k] / items[k][cid]["dir"] / "chart.svg").read_text(encoding="utf-8")).splitlines() for k in ("base", "pr102", "pr110")}
for other in ("pr102", "pr110"):
    d = [l for l in difflib.unified_diff(texts["base"], texts[other], lineterm="", n=0) if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    print(other, "changed lines:", len(d))
    for l in d[:4]:
        print("   ", l[:160])
print("pr102 vs pr110 equal:", texts["pr102"] == texts["pr110"])
