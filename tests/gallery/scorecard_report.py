"""Contact sheets, evidence copies and scorecard files for tests/gallery/scorecard.py."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import scorecard_fixtures as fixtures
from PIL import Image, ImageDraw

THEME_BACKGROUND = {"light": (255, 255, 255), "dark": (23, 27, 38)}
GENERATOR = ("python tests/gallery/scorecard.py render --output <dir>; "
             "python tests/gallery/scorecard.py capture --output <dir> --deps <worktree>")


def _rgb(value: str) -> tuple[float, float, float, float] | None:
    value = value.strip().lower()
    if value.startswith("#") and len(value) in (4, 7):
        digits = value[1:] if len(value) == 7 else "".join(c * 2 for c in value[1:])
        return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16), 1.0
    match = re.fullmatch(r"rgba?\(([^)]*)\)", value)
    if not match:
        return None
    parts = [float(p) for p in re.split(r"[ ,/]+", match.group(1).strip()) if p]
    return parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else 1.0


def contrast(foreground: str, alpha: float, background: tuple[int, int, int]) -> float | None:
    """WCAG 2 contrast of (alpha-blended) text against the chart background."""
    parsed = _rgb(foreground)
    if parsed is None:
        return None
    opacity = max(0.0, min(1.0, parsed[3] * (alpha if alpha == alpha else 1.0)))
    mixed = [opacity * parsed[i] + (1 - opacity) * background[i] for i in range(3)]

    def luminance(rgb: list[float] | tuple[int, int, int]) -> float:
        linear = [(c / 255) / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4 for c in rgb]
        return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]

    high, low = sorted((luminance(mixed), luminance(background)), reverse=True)
    return round((high + .05) / (low + .05), 2)


def text_contrast(capture: dict[str, Any], theme: str) -> list[dict[str, Any]]:
    """Distinct text colors drawn by the chart with their contrast on the theme background."""
    seen: dict[tuple[str, float], dict[str, Any]] = {}
    for entry in capture.get("svg_text", []) + capture.get("canvas_text", []):
        if not entry.get("text", "").strip():
            continue
        key = (entry.get("fill", ""), float(entry.get("alpha") if entry.get("alpha") is not None else 1))
        record = seen.setdefault(key, {"fill": key[0], "alpha": key[1], "count": 0, "example": entry["text"][:24],
                                       "contrast": contrast(key[0], key[1], THEME_BACKGROUND[theme])})
        record["count"] += 1
    return sorted(seen.values(), key=lambda r: (r["contrast"] is None, r["contrast"] or 0))


def _load(output: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    renders = json.loads((output / "renders.json").read_text(encoding="utf-8"))
    captures = json.loads((output / "captures.json").read_text(encoding="utf-8"))["captures"]
    return renders, {capture["shot"].rsplit("/", 1)[-1].removesuffix(".png"): capture for capture in captures}


def _tile(output: Path, capture: dict[str, Any] | None, label: str) -> Image.Image:
    if capture is None:
        tile = Image.new("RGB", (240, 60), (200, 0, 0))
        ImageDraw.Draw(tile).text((6, 20), f"MISSING {label}", fill=(255, 255, 255))
        return tile
    with Image.open(output / capture["shot"]) as image:
        bottom = min(image.height, int(capture.get("crop_bottom") or image.height))
        crop = image.convert("RGB").crop((10, 0, image.width - 10, max(40, bottom)))
    tile = Image.new("RGB", (crop.width, crop.height + 18), (60, 60, 60))
    tile.paste(crop, (0, 18))
    ImageDraw.Draw(tile).text((4, 3), label, fill=(255, 255, 0))
    return tile


def sheets(output: Path) -> int:
    renders, captures = _load(output)
    folder, evidence = output / "sheets", output / "evidence"
    folder.mkdir(exist_ok=True)
    evidence.mkdir(exist_ok=True)
    pairs = dict.fromkeys((item["engine"], item["kind"]) for item in renders["items"] if item["kind"] != "dashboard")
    for engine, kind in pairs:
        rows = [[_tile(output, captures.get(f"{engine}-{kind}-{theme}-{size}"), f"{engine} {kind} {theme} {size}")
                 for size in ("spec", "narrow")] for theme in fixtures.THEMES]
        width = max(sum(t.width for t in row) + 12 * (len(row) + 1) for row in rows)
        height = sum(max(t.height for t in row) for row in rows) + 12 * (len(rows) + 1)
        sheet, y = Image.new("RGB", (width, height), (128, 128, 128)), 12
        for row in rows:
            x = 12
            for tile in row:
                sheet.paste(tile, (x, y))
                x += tile.width + 12
            y += max(t.height for t in row) + 12
        sheet.save(folder / f"{engine}-{kind}.png", optimize=True)
    for name, capture in captures.items():
        with Image.open(output / capture["shot"]) as image:
            copy = image.convert("RGB")
        if copy.width > 1600:
            copy = copy.resize((1600, round(copy.height * 1600 / copy.width)), Image.Resampling.LANCZOS)
        target = evidence / f"{name}.png"
        copy.save(target, optimize=True)
        if target.stat().st_size > 300_000:
            copy.quantize(256, method=Image.Quantize.MEDIANCUT).save(target, optimize=True)
    _facts(output, renders, captures)
    print(json.dumps({"sheets": len(pairs), "evidence": len(captures)}))
    return 0


def _facts(output: Path, renders: dict[str, Any], captures: dict[str, dict[str, Any]]) -> None:
    """One text file per engine with what a reviewer needs next to each sheet."""
    by_engine: dict[str, list[str]] = {}
    for item in renders["items"]:
        lines = by_engine.setdefault(item["engine"], [])
        if item.get("size") == "narrow":
            continue
        lines.append(f"## {item['id']}")
        if "error" in item:
            lines.append(f"RENDER ERROR: {item['error']}")
            continue
        kind = item["kind"]
        lines.append(f"rendered={item['rendered_kinds']} counts={item['input_count']}->{item['output_count']} "
                     f"strategy={item['strategy']} oracle={item['oracle']}")
        lines.append("warnings: " + " | ".join(item["warnings"]))
        if kind != "dashboard":
            lines.append("expected: " + json.dumps(fixtures.expected(kind), default=str)[:400])
        names = [item["id"]] if kind != "dashboard" else [f"{item['id']}-{w}" for w, _ in ((1280, 0), (1920, 0))]
        if kind != "dashboard":
            names.append(item["id"].replace("-spec", "-narrow"))
        for name in names:
            capture = captures.get(name)
            if capture is None:
                lines.append(f"{name}: NOT CAPTURED")
                continue
            worst = [f"{c['fill']}@{c['alpha']:g}={c['contrast']} x{c['count']} '{c['example']}'"
                     for c in text_contrast(capture, item["theme"])[:3]]
            lines.append(f"{name}: status={capture['status']} readiness={capture.get('readiness')} "
                         f"console={len(capture['console_errors'])} pageerr={len(capture['page_errors'])} "
                         f"failedreq={len(capture['failed_requests'])} overflow_x={capture.get('overflow_x')} "
                         f"broken_words={len(capture.get('broken_words', []))} {capture.get('broken_words', [])[:6]} "
                         f"page_h={capture.get('page_height')} low-contrast: {'; '.join(worst)}")
            for key in ("console_errors", "page_errors", "failed_requests", "capture_error", "render_error"):
                if capture.get(key):
                    lines.append(f"  {key}: {str(capture[key])[:300]}")
    for engine, lines in by_engine.items():
        (output / "sheets" / f"facts-{engine}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build(output: Path, scores_dir: Path, notes: Path, evidence: str, target: Path, criteria: tuple[str, ...]) -> int:
    renders, captures = _load(output)
    scored: dict[tuple[str, str, str], dict[str, Any]] = {}
    for path in sorted(scores_dir.glob("*.json")):
        for record in json.loads(path.read_text(encoding="utf-8")):
            scored[(record["engine"], record["kind"], record["theme"])] = record
    records, missing = [], []
    for item in renders["items"]:
        if item["size"] == "narrow":
            continue
        key = (item["engine"], item["kind"], item["theme"])
        score = scored.get(key)
        if score is None or len(score["scores"]) != len(criteria):
            missing.append("-".join(key))
            continue
        names = ([f"{item['id']}-{w}" for w, _ in ((1280, 0), (1920, 0))] if item["kind"] == "dashboard"
                 else [item["id"], item["id"].replace("-spec", "-narrow")])
        shots = {name: f"{evidence}{name}.png" for name in names if name in captures}
        browser = [captures[name] for name in names if name in captures]
        total = sum(score["scores"])
        records.append({
            "engine": item["engine"], "kind": item["kind"], "theme": item["theme"],
            "size": (f"{item['spec']['width']}x{item['spec']['height']} at 1280x800 and 1920x1080"
                     if item["kind"] == "dashboard" else f"{item['spec']['width']}x{item['spec']['height']} and 240 wide"),
            "scores": score["scores"], "total": total, "pass": 0 not in score["scores"] and total >= 16,
            "defects": score.get("defects", []), "notes": score.get("notes", {}),
            "screenshot": shots.get(names[0], ""), "screenshots": shots,
            "browser_errors": sum(len(c["console_errors"]) + len(c["page_errors"]) + len(c["failed_requests"])
                                  for c in browser),
            "rendered_kinds": item.get("rendered_kinds", []), "warnings": item.get("warnings", []),
            "source_sha": renders["source_commit"], "generator": GENERATOR,
        })
    if missing:
        print(json.dumps({"missing_scores": missing}))
        return 1
    target.mkdir(parents=True, exist_ok=True)
    document = {"version": 1, "source_sha": renders["source_commit"], "criteria": list(criteria),
                "bar": "no 0 on any criterion and total >= 16 of 20", "generator": GENERATOR,
                "fixtures": "tests/gallery/scorecard_fixtures.py", "cases": records}
    (target / "visual-scorecard.json").write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                                                  encoding="utf-8", newline="\n")
    (target / "visual-scorecard.md").write_text(_markdown(records, renders, notes.read_text(encoding="utf-8")),
                                                encoding="utf-8", newline="\n")
    print(json.dumps({"cases": len(records), "passed": sum(r["pass"] for r in records)}))
    return 0


def _markdown(records: list[dict[str, Any]], renders: dict[str, Any], notes: str) -> str:
    index = {(r["engine"], r["kind"], r["theme"]): r for r in records}
    engines = list(dict.fromkeys(r["engine"] for r in records))
    kinds = list(dict.fromkeys(r["kind"] for r in records))

    def cell(engine: str, kind: str) -> str:
        parts = []
        for theme in fixtures.THEMES:
            record = index.get((engine, kind, theme))
            parts.append("n/a" if record is None else
                         f"[{record['total']}{'' if record['pass'] else ' F'}]({record['screenshot']})")
        return " / ".join(parts)

    lines = notes.split("<!-- matrix -->")[0].rstrip().splitlines()
    lines += ["", "Each cell is `light / dark` total out of 20, linked to the screenshot; `F` marks a fail "
              "(any 0, or total below 16).", "", "| Kind | " + " | ".join(engines) + " |",
              "|---|" + "---|" * len(engines)]
    lines += [f"| {kind} | " + " | ".join(cell(engine, kind) for engine in engines) + " |" for kind in kinds]
    lines += ["", "| Engine | Light pass | Dark pass | Mean total |", "|---|---|---|---|"]
    for engine in engines:
        rows = [r for r in records if r["engine"] == engine]
        light = [r for r in rows if r["theme"] == "light"]
        dark = [r for r in rows if r["theme"] == "dark"]
        lines.append(f"| {engine} | {sum(r['pass'] for r in light)} of {len(light)} | "
                     f"{sum(r['pass'] for r in dark)} of {len(dark)} | {sum(r['total'] for r in rows) / len(rows):.1f} |")
    tail = notes.split("<!-- matrix -->")[1] if "<!-- matrix -->" in notes else ""
    return "\n".join(lines) + "\n" + tail.lstrip("\n").rstrip() + "\n"
