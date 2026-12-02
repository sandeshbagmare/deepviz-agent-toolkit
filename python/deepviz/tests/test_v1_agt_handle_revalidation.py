"""AGT regression #89: file-backed render handles revalidate their source."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from deepviz.tools import ToolSession

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue", "aggregation": "none"}


@pytest.mark.parametrize("change", ["deleted", "replaced-with-directory"])
def test_render_revalidates_file_handles_without_breaking_inline_handles(
    tmp_path: Path, change: str,
) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    source = data_dir / "rows.json"
    source.write_text(json.dumps(ROWS), encoding="utf-8")
    output_dir = tmp_path / "output"
    session = ToolSession(output_dir, data_dir=data_dir)

    file_handle = session.normalize_data({"file": "rows.json"})["dataset_id"]
    copied_file_handle = session.normalize_data(json.dumps({"dataset_id": file_handle}))["dataset_id"]
    inline_handle = session.normalize_data(ROWS)["dataset_id"]
    copied_inline_handle = session.normalize_data(json.dumps({"dataset_id": inline_handle}))["dataset_id"]

    source.unlink()
    if change == "replaced-with-directory":
        source.mkdir()

    for handle in (file_handle, copied_file_handle):
        for reference in ({"dataset_id": handle}, json.dumps({"dataset_id": handle})):
            with pytest.raises(ValueError, match="File does not exist in the configured data directory") as error:
                session.render_chart("echarts", reference, SPEC)
            assert str(data_dir.resolve()) not in str(error.value)
            assert str(source.resolve()) not in str(error.value)

    # Rejecting stale file authority happens before a render directory is created.
    assert not output_dir.exists()

    for reference in (
        {"dataset_id": inline_handle},
        json.dumps({"dataset_id": copied_inline_handle}),
    ):
        assert session._source(reference) == ROWS
    rendered = session.render_chart("echarts", json.dumps({"dataset_id": copied_inline_handle}), SPEC)
    assert rendered["input_count"] == rendered["output_count"] == 2
    assert all(Path(path).is_file() for path in rendered["paths"])
