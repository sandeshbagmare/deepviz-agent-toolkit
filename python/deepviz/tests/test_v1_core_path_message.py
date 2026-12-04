"""D-006a: a one-line data string that names a data file is rejected with the explicit file forms."""
from __future__ import annotations

from pathlib import Path

import pytest
from deepviz.models import ChartSpec
from deepviz.normalize import normalize

EXPLICIT = r'pathlib\.Path.*\{"file": '
CSV = "region,revenue\nNorth,10\nSouth,20\n"


@pytest.mark.parametrize("name", ["sales.csv", "sales,2026.csv", "nested/orders.jsonl", "export.JSON", "data.parquet"])
@pytest.mark.parametrize("format", ["auto", "csv", "tsv", "json", "jsonl"])
def test_existing_file_path_string_is_not_read_and_names_the_explicit_forms(tmp_path, name: str, format: str) -> None:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(CSV, encoding="utf-8")
    with pytest.raises(ValueError, match=EXPLICIT):
        normalize(str(path), ChartSpec(kind="table", format=format))


@pytest.mark.parametrize("data", ["sales.csv", "  exports/orders.ndjson\n", b"orders.tsv", "C:\\data\\q1,q2.csv"])
def test_relative_or_missing_path_strings_name_the_explicit_forms(data: str | bytes) -> None:
    with pytest.raises(ValueError, match=EXPLICIT):
        normalize(data, ChartSpec(kind="table"))


@pytest.mark.parametrize(("data", "expected"), [
    ("region,revenue", []),
    (CSV, [{"region": "North", "revenue": 10}, {"region": "South", "revenue": 20}]),
    ("file,rows\nsales.csv,3\n", [{"file": "sales.csv", "rows": 3}]),
    ('[{"file": "sales.csv"}]', [{"file": "sales.csv"}]),
])
def test_content_strings_parse_as_before(data: str, expected: list) -> None:
    assert normalize(data, ChartSpec(kind="table")).records == expected


def test_path_object_still_reads_the_file(tmp_path) -> None:
    path = tmp_path / "sales,2026.csv"
    path.write_text(CSV, encoding="utf-8")
    records = normalize(Path(path), ChartSpec(kind="table")).records
    assert records == [{"region": "North", "revenue": 10}, {"region": "South", "revenue": 20}]
