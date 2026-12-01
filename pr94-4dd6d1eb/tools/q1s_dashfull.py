"""Full-page dashboard sheets for PR #94 (the q1s_sheets dashboard tiles stop after the first panel row)."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from q1s_sheets import _sheet  # noqa: E402

ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")


def full(run: Path, name: str, label: str, scale: float) -> Image.Image:
    with Image.open(run / "shots" / f"{name}.png") as image:
        image = image.convert("RGB")
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    tile = Image.new("RGB", (image.width, image.height + 16), (40, 40, 40))
    tile.paste(image, (0, 16))
    ImageDraw.Draw(tile).text((3, 2), label, fill=(255, 255, 0))
    return tile


def main(base: Path, head: Path, out: Path) -> None:
    for engine in ("echarts", "matplotlib"):
        rows = [[full(run, f"{engine}-dash4-{theme}-1280", f"{tag} {engine} {theme} 1280", .6)
                 for run, tag in ((base, "base"), (head, "head"))] for theme in ("light", "dark")]
        _sheet(rows, out / f"{engine}-dash4-1280-full.png")
    for theme in ("light", "dark"):
        rows = [[full(head, f"{e}-dash4-{theme}-1920", f"head {e} {theme} 1920", .27) for e in group]
                for group in (ENGINES[:3], ENGINES[3:])]
        _sheet(rows, out / f"all-dash4-{theme}-1920-head.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
