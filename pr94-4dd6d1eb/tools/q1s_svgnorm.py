import json, re
from pathlib import Path
o = Path(r"C:\Users\bagma\dv-v1\out\Q1S\pr94")
a = {i["id"]: i for i in json.loads((o / "head-4dd6d1eb/renders.json").read_text(encoding="utf-8"))["items"]}
b = {i["id"]: i for i in json.loads((o / "head-2139cf1d/renders.json").read_text(encoding="utf-8"))["items"]}
def norm(text):
    text = re.sub(r"<dc:date>[^<]*</dc:date>", "", text)
    ids = {}
    def sub(m):
        return ids.setdefault(m.group(0), f"ID{len(ids)}")
    return re.sub(r"\b(p|m|[a-z]{1,2})[0-9a-f]{8,}\b", sub, text)
same = 0; bad = []
for cid, item in a.items():
    if "chart.svg" in item["files"] and cid.startswith("matplotlib"):
        ta = (o / "head-4dd6d1eb" / item["dir"] / "chart.svg").read_text(encoding="utf-8")
        tb = (o / "head-2139cf1d" / b[cid]["dir"] / "chart.svg").read_text(encoding="utf-8")
        if norm(ta) == norm(tb): same += 1
        else:
            bad.append(cid)
            la, lb = norm(ta).splitlines(), norm(tb).splitlines()
            first = next((i for i, (x, y) in enumerate(zip(la, lb)) if x != y), None)
            print(cid, "first diff line", first, (la[first][:120], lb[first][:120]) if first is not None else (len(la), len(lb)))
print(json.dumps({"matplotlib_svgs_equal_after_normalising_date_and_ids": same, "still_different": bad[:5]}))
