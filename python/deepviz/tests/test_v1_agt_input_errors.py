"""AGT Wave 1 red tests: tool inputs that are almost a handle or a file reference.

Agents often send a bare dataset_id string, a path string, or a handle with extra keys. Today the
first two fail with a JSON parser message that does not say how to fix the call, and the third is
silently profiled as one inline record. Expected behavior below is AGT's proposal (fix plan
AGT-4, AGT-5); it stays red until LEAD accepts it.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from deepviz.tools import ToolSession

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]


@pytest.fixture
def session(tmp_path: Path) -> ToolSession:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")
    return ToolSession(tmp_path / "out", data_dir=data_dir)


@pytest.mark.parametrize("extra", [{"goal": "trend"}, {"format": "json"}])
def test_handle_with_extra_keys_is_rejected_not_profiled_as_a_record(session: ToolSession, extra: dict):
    handle = session.normalize_data(ROWS)["dataset_id"]
    with pytest.raises(ValueError, match="exactly"):
        session.recommend_chart({"dataset_id": handle, **extra})


@pytest.mark.parametrize("extra", [{"format": "csv"}, {"data_path": "rows"}])
def test_file_reference_with_extra_keys_is_rejected_not_profiled_as_a_record(session: ToolSession, extra: dict):
    with pytest.raises(ValueError, match="exactly"):
        session.normalize_data({"file": "rows.json", **extra})


@pytest.mark.parametrize("form", ["bare", "json-quoted"])
def test_bare_dataset_id_string_error_says_how_to_wrap_it(session: ToolSession, form: str):
    handle = session.normalize_data(ROWS)["dataset_id"]
    data = handle if form == "bare" else json.dumps(handle)
    with pytest.raises(ValueError) as error:
        session.recommend_chart(data)
    assert '{"dataset_id"' in str(error.value)
    assert "file path" not in str(error.value)


def test_path_string_error_says_how_to_reference_a_file(session: ToolSession, tmp_path: Path):
    with pytest.raises(ValueError) as error:
        session.normalize_data(str(tmp_path / "data" / "rows.json"))
    assert '{"file"' in str(error.value)
