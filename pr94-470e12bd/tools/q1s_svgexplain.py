"""Explain chart.svg-only differences in a q1s_compare JSON: equal once embedded PNG data and the
image ids Matplotlib derives from those bytes are removed, with equal decoded pixels."""
import base64
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from q1s_compare import _norm  # noqa: E402

PNG = r"data:image/png;base64,\s*([A-Za-z0-9+/=\s]+)"


def parts(text):
    blobs = [re.sub(r"\s", "", x) for x in re.findall(PNG, text)]
    rest = re.sub(r"\bimage[0-9a-f]{10}\b", "imageID", re.sub(PNG, "data:image/png;base64,", text))
    return blobs, _norm(rest)


def pixels(blob):
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(blob))).convert("RGBA"))


cmp = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
base, head = Path(cmp["base"]), Path(cmp["head"])
items = {run: {i["id"]: i for i in json.loads((run / "renders.json").read_text(encoding="utf-8"))["items"]}
         for run in (base, head)}
out = {}
for cid, info in sorted(cmp["changed"].items()):
    if info["files"] != ["chart.svg"]:
        out[cid] = f"other files changed: {info['files']}"
        continue
    (b1, r1), (b2, r2) = (parts((run / items[run][cid]["dir"] / "chart.svg").read_text(encoding="utf-8"))
                          for run in (base, head))
    out[cid] = {"embedded_pngs": len(b1), "svg_equal_without_png_data_and_image_ids": r1 == r2,
                "decoded_pixels_equal": len(b1) == len(b2) and all(np.array_equal(pixels(x), pixels(y))
                                                                  for x, y in zip(b1, b2)),
                "warnings_equal": info["warnings"][0] == info["warnings"][1]}
Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(out))