"""Independent exact-source PR180 new40, path232 and existingAGT53 public tests."""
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
    "python/deepviz/tests/test_v1_agt_typed_data_release.py",
    "python/deepviz/tests/test_v1_core_path_guidance.py",
    "python/deepviz/tests/test_v1_core_path_message.py",
    "python/deepviz/tests/test_v1_agt_cli_errors.py",
    "python/deepviz/tests/test_v1_agt_handle_revalidation.py",
    "python/deepviz/tests/test_v1_agt_mcp_resource_lifetime.py",
    "python/deepviz/tests/test_v1_agt_release_security.py",
    "python/deepviz/tests/test_v1_agt_render_limit_errors.py",
    "python/deepviz/tests/test_v1_agt_tool_errors.py",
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
    assert proof["source_sha"] == "a02f2881ccd9b5ecb55b1a5093bf6cbd88cd5f43"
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
        "pytest", "mcp", "langchain-core", "deepagents", "pydantic", "matplotlib", "vl-convert-python",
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
    assert counts == {"test_v1_agt_typed_data_release": 40, "test_v1_core_path_guidance": 198,
        "test_v1_core_path_message": 34, "test_v1_agt_cli_errors": 2, "test_v1_agt_handle_revalidation": 5,
        "test_v1_agt_mcp_resource_lifetime": 4, "test_v1_agt_release_security": 2,
        "test_v1_agt_render_limit_errors": 20, "test_v1_agt_tool_errors": 20}, counts
    assert len(cases) == 325
    assert len({(case.get("classname"), case.get("name")) for case in cases}) == 325
    assert all(all(case.find(tag) is None for tag in ("failure", "error", "skipped")) for case in cases)
    assert any(case.get("name") == "test_all_seven_agent_and_mcp_tools_publish_the_data_schema" for case in cases)
    assert any(case.get("name") == "test_lifespan_cleanup_tolerates_an_in_flight_render" for case in cases)
    runtime_property, = [prop for prop in report.iter("property") if prop.get("name") == "agt-d025-runtime"]
    runtime = json.loads(runtime_property.get("value"))
    assert runtime["pid"] == proof["pid"]
    assert runtime["tools_sha256"] == proof["files"]["python/deepviz/src/deepviz/tools.py"]["sha256"]
    proof["test_module_runtime"] = runtime
    proof["cases"] = [case.attrib for case in cases]
    proof["junit_suites"] = [suite.attrib for suite in report.iter("testsuite")]
    proof["passed"] = 325
    proof["failed"] = proof["errors"] = proof["skipped"] = 0
    for relative, record in proof["files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == record["sha256"], relative
    assert git("diff", "--name-only") == b""
    assert git("rev-parse", "HEAD").decode().strip() == proof["source_sha"]
    proof["exit_code"] = 0
finally:
    proof["elapsed_seconds"] = perf_counter() - STARTED
    (OUT / "provenance.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
