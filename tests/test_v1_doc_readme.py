from __future__ import annotations

import re
import struct
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
MAX_IMAGE_WIDTH = 1600
MAX_IMAGE_BYTES = 300 * 1024
LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
HEADING_PATTERN = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
FENCE_PATTERN = re.compile(r"```([^\n]*)\n(.*?)```", re.DOTALL)
IMPORT_PATTERN = re.compile(r"import\s*\{([^}]*)\}\s*from\s*'([^']+)'\s*;")


def _local_target(target: str) -> tuple[Path, str] | None:
    url = urlsplit(target)
    if url.scheme or url.netloc:
        return None
    local_path = unquote(url.path).lstrip("/")
    path = ROOT / local_path if local_path else README
    return path, unquote(url.fragment)


def _heading_ids(path: Path) -> set[str]:
    headings: set[str] = set()
    counts: dict[str, int] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HEADING_PATTERN.match(line)
        if match is None:
            continue
        title = re.sub(r"[^\w -]", "", match.group(1).lower())
        slug = re.sub(r"\s+", "-", title.strip())
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        headings.add(slug if count == 0 else f"{slug}-{count}")
    return headings


def _png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as image:
        header = image.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n", f"README image is not a PNG: {path}"
    assert header[12:16] == b"IHDR", f"README image has no PNG header: {path}"
    return struct.unpack(">II", header[16:24])


def test_readme_local_links_and_anchors_resolve() -> None:
    markdown = README.read_text(encoding="utf-8")
    for target in LINK_PATTERN.findall(markdown):
        local = _local_target(target)
        if local is None:
            continue
        path, fragment = local
        assert path.exists(), f"README link does not exist: {target}"
        if fragment:
            assert path.is_file(), f"README anchor target is not a file: {target}"
            assert fragment in _heading_ids(path), f"README anchor does not exist: {target}"


def test_readme_images_are_local_pngs_within_size_limits() -> None:
    markdown = README.read_text(encoding="utf-8")
    for target in IMAGE_PATTERN.findall(markdown):
        local = _local_target(target)
        assert local is not None, f"README image must be a local file: {target}"
        path, _ = local
        assert path.suffix.lower() == ".png", f"README screenshot must be PNG: {target}"
        assert path.is_file(), f"README image does not exist: {target}"
        assert path.stat().st_size <= MAX_IMAGE_BYTES, f"README image exceeds 300 KiB: {target}"
        width, height = _png_dimensions(path)
        assert width > 0 and height > 0, f"README image has invalid dimensions: {target}"
        assert width <= MAX_IMAGE_WIDTH, f"README image exceeds 1,600 px width: {target}"


def test_readme_links_to_runnable_existing_example_scripts() -> None:
    markdown = README.read_text(encoding="utf-8")
    examples = []
    for target in LINK_PATTERN.findall(markdown):
        local = _local_target(target)
        if local is None:
            continue
        path, _ = local
        if path.is_relative_to(ROOT / "examples") and path.suffix == ".py":
            examples.append((target, path))

    assert examples, "README must link to at least one runnable Python example"
    for target, path in examples:
        assert path.is_file(), f"README example does not exist: {target}"
        source = path.read_text(encoding="utf-8")
        assert 'if __name__ == "__main__":' in source, f"README example is not directly runnable: {target}"


def test_typescript_quickstart_uses_the_real_package_api() -> None:
    markdown = README.read_text(encoding="utf-8")
    blocks = [body for language, body in FENCE_PATTERN.findall(markdown) if language.strip() == "ts"]
    assert blocks, "README must contain a TypeScript quickstart"
    quickstart = "\n".join(blocks)

    imports: dict[str, set[str]] = {}
    for names, module in IMPORT_PATTERN.findall(quickstart):
        imports.setdefault(module, set()).update(
            name.strip().removeprefix("type ") for name in names.split(",")
        )
    assert {"render", "ChartSpecInput"} <= imports.get("@deepviz/agent-toolkit", set())
    assert "writeFile" in imports.get("node:fs/promises", set())
    assert "writeFile" not in imports.get("@deepviz/agent-toolkit", set()), (
        "writeFile is a Node.js caller API, not a package export"
    )
    assert "render(" in quickstart
    assert "writeFile(" in quickstart