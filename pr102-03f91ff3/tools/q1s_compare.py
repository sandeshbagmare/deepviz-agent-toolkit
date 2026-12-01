"""Compare two render folders (renders.json) file by file. Usage: q1s_compare.py <base dir> <head dir> <out json>

Matplotlib SVGs are compared after removing <dc:date> and renumbering random ids.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path


def _norm(text: str) -> str:
    text = re.sub(r"<dc:date>[^<]*</dc:date>", "", text)
    ids: dict[str, str] = {}
    return re.sub(r"\b(p|m|[a-z]{1,2})[0-9a-f]{8,}\b", lambda m: ids.setdefault(m.group(0), f"ID{len(ids)}"), text)


def _same(a: Path, b: Path) -> bool:
    if hashlib.sha256(a.read_bytes()).digest() == hashlib.sha256(b.read_bytes()).digest():
        return True
    if a.suffix == ".svg":
        return _norm(a.read_text(encoding="utf-8")) == _norm(b.read_text(encoding="utf-8"))
    return False


def main(base: Path, head: Path, out: Path) -> None:
    load = lambda run: {i["id"]: i for i in json.loads((run / "renders.json").read_text(encoding="utf-8"))["items"]}
    before, after = load(base), load(head)
    result: dict = {"base": str(base), "head": str(head), "identical": [], "changed": {}, "errors": {}}
    for case_id, item in after.items():
        old = before.get(case_id)
        if old is None or "error" in item or "error" in old:
            result["errors"][case_id] = [old and old.get("error"), item.get("error")]
            continue
        files = [n for n in item["files"] if n != "manifest.json"]
        changed = [n for n in files if n not in old["files"] or not _same(base / old["dir"] / n, head / item["dir"] / n)]
        if changed or old.get("warnings") != item.get("warnings") or old.get("oracle") != item.get("oracle"):
            result["changed"][case_id] = {"files": changed, "warnings": [old.get("warnings"), item.get("warnings")],
                                          "oracle": [old.get("oracle"), item.get("oracle")]}
        else:
            result["identical"].append(case_id)
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps({"compared": len(after), "identical": len(result["identical"]), "changed": sorted(result["changed"]),
                      "errors": result["errors"]}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
