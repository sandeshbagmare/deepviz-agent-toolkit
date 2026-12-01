"""AGT Wave 1 red test: every documented normalize error leaves the CLI with exit 2 and one line.

normalize() documents ValueError and TypeError for malformed data; cli.main catches only
ValueError, OSError and ImportError, so a TypeError prints a traceback and exits 1 (AGT-2).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


def test_cli_unsupported_column_type_is_a_clean_error(tmp_path: Path):
    pa = pytest.importorskip("pyarrow")
    parquet = pytest.importorskip("pyarrow.parquet")
    source = tmp_path / "durations.parquet"
    parquet.write_table(pa.table({"m": ["Jan", "Feb"], "d": pa.array([5, 7], type=pa.duration("s"))}), source)
    completed = subprocess.run(
        [sys.executable, "-m", "deepviz.cli", "normalize", str(source), "--output-dir", str(tmp_path / "out")],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert "Traceback" not in completed.stderr, completed.stderr
    assert completed.returncode == 2
    assert completed.stderr.startswith("deepviz: error: ") and not completed.stdout
