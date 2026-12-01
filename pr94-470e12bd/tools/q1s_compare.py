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


PIXEL_EQUAL: list[str] = []


def _blobs(text: str) -> list[str]:
    return re.findall(r"data:image/png;base64,\s*([A-Za-z0-9+/=\s]+)", text)


def _svg_pixels_equal(a: Path, first: str, second: str) -> bool:
    """Equal SVG apart from the encoding of embedded PNGs whose decoded pixels are equal."""
    import base64
    import io

    import numpy as np
    from PIL import Image

    strip = lambda t: re.sub(r"data:image/png;base64,\s*[A-Za-z0-9+/=\s]+", "data:image/png;base64,", t)  # noqa: E731
    one, two = _blobs(first), _blobs(second)
    if not one or len(one) != len(two) or _norm(strip(first)) != _norm(strip(second)):
        return False
    decode = lambda b: np.asarray(Image.open(io.BytesIO(base64.b64decode(re.sub(r"\s", "", b)))).convert("RGBA"))  # noqa: E731
    if all(np.array_equal(decode(x), decode(y)) for x, y in zip(one, two)):
        PIXEL_EQUAL.append(a.as_posix())
        return True
    return False


def _same(a: Path, b: Path) -> bool:
    if hashlib.sha256(a.read_bytes()).digest() == hashlib.sha256(b.read_bytes()).digest():
        return True
    if a.suffix == ".svg":
        first, second = a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8")
        return _norm(first) == _norm(second) or _svg_pixels_equal(a, first, second)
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
