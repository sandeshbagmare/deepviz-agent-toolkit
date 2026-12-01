"""AGT-2 (#80), ruling D-005: the CLI reports a TypeError input error exactly like a ValueError.

normalize() documents ValueError and TypeError for malformed data; cli.main caught only ValueError,
OSError and ImportError, so a TypeError printed a traceback and exited 1.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROWS = [{"m": "Jan", "d": 5}, {"m": "Feb", "d": 7}]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "deepviz.cli", *args],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)


@pytest.mark.parametrize("case", ["type-error", "value-error"])
def test_cli_input_errors_exit_2_with_one_error_line(tmp_path: Path, case: str):
    out = str(tmp_path / "out")
    if case == "type-error":
        pa = pytest.importorskip("pyarrow")
        parquet = pytest.importorskip("pyarrow.parquet")
        source = tmp_path / "durations.parquet"
        parquet.write_table(pa.table({"m": ["Jan", "Feb"], "d": pa.array([5, 7], type=pa.duration("s"))}), source)
        completed = run_cli("normalize", str(source), "--output-dir", out)
        message = "Unsupported record value: timedelta"
    else:
        source, spec = tmp_path / "rows.json", tmp_path / "spec.json"
        source.write_text(json.dumps(ROWS), encoding="utf-8")
        spec.write_text(json.dumps({"kind": "bar", "x": "missing", "y": "d"}), encoding="utf-8")
        completed = run_cli("normalize", str(source), "--spec", str(spec), "--output-dir", out)
        message = "Requested fields are missing from input: missing"
    assert "Traceback" not in completed.stderr, completed.stderr
    assert completed.returncode == 2
    assert completed.stderr == f"deepviz: error: {message}\n" and not completed.stdout
    assert not list((tmp_path / "out").rglob("*"))
