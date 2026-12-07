"""Independent exact-source execution of the existing 148 PR173 path cases only."""
from __future__ import annotations

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from importlib import import_module, metadata
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from time import perf_counter
from xml.etree import ElementTree as ET

STARTED = perf_counter()
ROOT = Path.cwd().resolve()
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
FILES = (
    "python/deepviz/tests/test_v1_core_path_guidance.py",
    "python/deepviz/tests/test_v1_core_path_message.py",
)
proof: dict = {
    "source_sha": os.environ["PRODUCT_SHA"],
    "reviewer_session": os.environ["REVIEW_SESSION"],
    "evidence_sha": os.environ["GITHUB_SHA"],
    "run_id": os.environ["GITHUB_RUN_ID"],
    "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
    "python": sys.version,
    "pid": os.getpid(),
    "imports": {},
    "files": {},
    "exit_code": 1,
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


try:
    assert proof["source_sha"] == "58d787c98a00deddf6b38354e7ef44b1e13f031e"
    assert git("rev-parse", "HEAD").decode().strip() == proof["source_sha"]
    assert "PYTHONPATH" not in os.environ
    assert not OUT.is_relative_to(ROOT)
    source_paths = list(FILES)
    for name in ("tools", "mcp_server", "models", "normalize", "render", "engines", "recommend"):
        module = import_module("deepviz." + name)
        path = Path(module.__file__).resolve()
        assert path.is_relative_to(ROOT / "python/deepviz/src/deepviz"), str(path)
        proof["imports"][name] = str(path)
        source_paths.append(path.relative_to(ROOT).as_posix())
    for relative in source_paths:
        recorded = git("show", f"{proof['source_sha']}:{relative}")
        actual = (ROOT / relative).read_bytes()
        assert recorded == actual, relative
        proof["files"][relative] = {"sha256": hashlib.sha256(actual).hexdigest(), "bytes": len(actual)}
    proof["versions"] = {name: metadata.version(name) for name in (
        "pytest", "mcp", "langchain-core", "deepagents", "pydantic", "matplotlib",
    )}
    (OUT / "source-sha.txt").write_text(proof["source_sha"] + "\n", encoding="utf-8")
    args = ["-q", "--strict-markers", "-p", "no:cacheprovider", "--basetemp",
            str(OUT / f"pytest-{proof['run_id']}-{proof['run_attempt']}"),
            "--junitxml=" + str(OUT / "focused.xml"), *FILES]
    proof["command"] = "pytest.main(" + repr(args) + ")"
    proof["equivalent_cli"] = shlex.join([sys.executable, "-m", "pytest", *args])
    import pytest

    ran_at = perf_counter()
    with (OUT / "pytest.log").open("w", encoding="utf-8") as log, redirect_stdout(log), redirect_stderr(log):
        result = pytest.main(args)
    proof["pytest_exit"] = int(result)
    proof["pytest_wall_seconds"] = perf_counter() - ran_at
    print((OUT / "pytest.log").read_text(encoding="utf-8"), flush=True)
    assert result == 0, result
    report = ET.parse(OUT / "focused.xml").getroot()
    cases = list(report.iter("testcase"))
    counts = Counter(case.get("classname", "").rsplit(".", 1)[-1] for case in cases)
    assert counts == {"test_v1_core_path_guidance": 114, "test_v1_core_path_message": 34}, counts
    assert len(cases) == 148
    assert len({(case.get("classname"), case.get("name")) for case in cases}) == 148
    assert all(all(case.find(tag) is None for tag in ("failure", "error", "skipped")) for case in cases)
    assert any(case.get("name") == "test_mcp_returns_path_guidance_for_raw_and_encoded_strings" for case in cases)
    assert sum(case.get("name", "").startswith("test_agent_receives_path_guidance_as_error_result[") for case in cases) == 6
    proof["cases"] = [case.attrib for case in cases]
    proof["junit_suites"] = [suite.attrib for suite in report.iter("testsuite")]
    proof["passed"] = 148
    proof["failed"] = proof["errors"] = proof["skipped"] = 0
    for relative, record in proof["files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == record["sha256"], relative
    assert git("diff", "--name-only") == b""
    assert git("rev-parse", "HEAD").decode().strip() == proof["source_sha"]
    proof["exit_code"] = 0
finally:
    proof["elapsed_seconds"] = perf_counter() - STARTED
    (OUT / "provenance.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
