import hashlib, json
from pathlib import Path
o = Path(r"C:\Users\bagma\dv-v1\out\Q1S\pr94")
a = {i["id"]: i for i in json.loads((o / "head-4dd6d1eb/renders.json").read_text(encoding="utf-8"))["items"]}
b = {i["id"]: i for i in json.loads((o / "head-2139cf1d/renders.json").read_text(encoding="utf-8"))["items"]}
same = diff = 0
diffs = []
for cid, item in a.items():
    fa, fb = o / "head-4dd6d1eb" / item["dir"], o / "head-2139cf1d" / b[cid]["dir"]
    for name in item["files"]:
        if name == "manifest.json":
            continue
        ha = hashlib.sha256((fa / name).read_bytes()).hexdigest()
        hb = hashlib.sha256((fb / name).read_bytes()).hexdigest()
        if ha == hb:
            same += 1
        else:
            diff += 1; diffs.append(f"{cid}/{name}")
print(json.dumps({"compared_files": same + diff, "identical": same, "different": diff, "examples": diffs[:8]}))
