import base64, io, json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
q = Path(r"C:\Users\bagma\dv-v1\out\Q1S\q")
runs = {p.name.split("-")[0]: p for p in q.iterdir() if p.is_dir()}
items = {k: {i["id"]: i for i in json.loads((v / "renders.json").read_text(encoding="utf-8"))["items"]} for k, v in runs.items()}
for cid in ("matplotlib-heatmap-light-spec", "matplotlib-heatmap-dark-narrow"):
    arrays = {}
    for k in ("base", "pr102", "pr110"):
        svg = (runs[k] / items[k][cid]["dir"] / "chart.svg").read_text(encoding="utf-8")
        blobs = re.findall(r'data:image/png;base64,\s*([A-Za-z0-9+/=\s]+)', svg)
        arrays[k] = [np.asarray(Image.open(io.BytesIO(base64.b64decode(re.sub(r"\s", "", b)))).convert("RGBA")) for b in blobs]
    same = all(len(arrays[k]) == len(arrays["base"]) and all(np.array_equal(x, y) for x, y in zip(arrays[k], arrays["base"])) for k in ("pr102", "pr110"))
    print(cid, "embedded PNGs:", len(arrays["base"]), "decoded pixels equal across base/pr102/pr110:", same)
