"""Independent exact-source rerun of the existing PR170 regression tests only."""
from __future__ import annotations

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
    "python/deepviz/tests/test_v1_agt_mcp_resource_lifetime.py",
    "python/deepviz/tests/test_v1_agt_handle_revalidation.py",
    "python/deepviz/tests/test_v1_agt_release_security.py",
)
EXPECTED_CASES = {
    "test_sdk_artifact_byte_capacity_is_atomic_and_preserves_issued_content",
    "test_failed_resource_capture_publishes_nothing_and_releases_capacity",
    "test_sdk_lifespan_cleanup_expires_resources_and_preserves_host_files",
    "test_lifespan_cleanup_tolerates_an_in_flight_render",
    "test_render_revalidates_file_handles_without_breaking_inline_handles[deleted]",
    "test_render_revalidates_file_handles_without_breaking_inline_handles[replaced-with-directory]",
    "test_recommend_revalidates_file_handles_and_never_uses_missing_authority[deleted]",
    "test_recommend_revalidates_file_handles_and_never_uses_missing_authority[replaced-with-directory]",
    "test_changed_file_is_reprofiled_and_render_reads_current_content",
    "test_tool_input_url_is_rejected_without_opening_a_connection[file-reference]",
    "test_tool_input_url_is_rejected_without_opening_a_connection[json-file-reference]",
}
proof: dict = {
    "source_sha": os.environ["PRODUCT_SHA"],
    "reviewer_session": os.environ["REVIEW_SESSION"],
    "evidence_sha": os.environ["GITHUB_SHA"],
    "run_id": os.environ["GITHUB_RUN_ID"],
    "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
    "python": sys.version,
    "files": {},
    "exit_code": 1,
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


try:
    assert proof["source_sha"] == "90e2388d1f1606fa0c2053f8a27b99753d2a72f8"
    assert git("rev-parse", "HEAD").decode().strip() == proof["source_sha"]
    assert "PYTHONPATH" not in os.environ
    assert not OUT.is_relative_to(ROOT)
    source_paths = list(FILES)
    for name in ("tools", "mcp_server", "models", "normalize", "render", "engines"):
        module = import_module("deepviz." + name)
        path = Path(module.__file__).resolve()
        assert path.is_relative_to(ROOT / "python/deepviz/src/deepviz"), str(path)
        source_paths.append(path.relative_to(ROOT).as_posix())
    for relative in source_paths:
        recorded = git("show", f"{proof['source_sha']}:{relative}")
        actual = (ROOT / relative).read_bytes()
        assert recorded == actual, relative
        proof["files"][relative] = {"sha256": hashlib.sha256(actual).hexdigest(), "bytes": len(actual)}
    proof["versions"] = {name: metadata.version(name) for name in ("pytest", "mcp", "pydantic", "matplotlib")}
    (OUT / "source-sha.txt").write_text(proof["source_sha"] + "\n", encoding="utf-8")
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--basetemp",
            str(OUT / f"pytest-{proof['run_id']}-{proof['run_attempt']}"),
            "--junitxml=" + str(OUT / "focused.xml"), *FILES]
    proof["command"] = shlex.join(args)
    ran_at = perf_counter()
    completed = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=240, check=False)
    proof["pytest_exit"] = completed.returncode
    proof["pytest_wall_seconds"] = perf_counter() - ran_at
    (OUT / "pytest.log").write_text(completed.stdout + completed.stderr, encoding="utf-8")
    print(completed.stdout, flush=True)
    print(completed.stderr, flush=True)
    assert completed.returncode == 0, completed.returncode
    report = ET.parse(OUT / "focused.xml").getroot()
    cases = list(report.iter("testcase"))
    assert len(cases) == len(EXPECTED_CASES) == 11
    assert {case.get("name") for case in cases} == EXPECTED_CASES
    assert all(all(case.find(tag) is None for tag in ("failure", "error", "skipped")) for case in cases)
    proof["cases"] = [case.attrib for case in cases]
    proof["junit_suites"] = [suite.attrib for suite in report.iter("testsuite")]
    proof["passed"] = 11
    proof["failed"] = proof["errors"] = proof["skipped"] = 0
    for relative, record in proof["files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == record["sha256"], relative
    assert git("diff", "--name-only") == b""
    assert git("rev-parse", "HEAD").decode().strip() == proof["source_sha"]
    proof["exit_code"] = 0
finally:
    proof["elapsed_seconds"] = perf_counter() - STARTED
    (OUT / "provenance.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
