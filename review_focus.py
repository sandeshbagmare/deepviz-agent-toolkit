"""Execute the existing frozen PR161 assertions and retain exact-source proof."""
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

START = perf_counter()
ROOT = Path.cwd().resolve()
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
EXPECTED = json.loads((Path(__file__).parent / "expected_cases.json").read_text())
SHA = "94dd6241eac4c8c43020cea26978fd56757f7988"
RUNTIME = "7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412"
REGRESSION = "python/deepviz/tests/test_v1_r3_final_pixels.py"
AFFECTED = ["python/deepviz/tests/" + name for name in (
    "test_backend_antv.py", "test_v1_r3_g2_essentials.py", "test_v1_r3_release_blockers.py",
    "test_v1_r3_funnel_precision.py", "test_browser_acceptance.py")]
proof: dict = {"source_sha": os.environ["SOURCE_SHA"], "evidence_sha": os.environ["GITHUB_SHA"],
               "session": os.environ["REVIEW_SESSION"], "frozen_author_runner": "9117b9272d4ef39782457778cd885da0e5e79da6",
               "run_id": os.environ["GITHUB_RUN_ID"], "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
               "python": sys.version, "files": {}, "commands": [], "exit_code": 1}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def run(name: str, args: list[str]) -> subprocess.CompletedProcess:
    started = perf_counter()
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=900, check=False)
    (OUT / f"{name}.log").write_text(result.stdout + result.stderr, encoding="utf-8")
    proof["commands"].append({"name": name, "command": shlex.join(args), "exit_code": result.returncode,
                              "elapsed_seconds": perf_counter() - started})
    print(result.stdout, flush=True)
    print(result.stderr, flush=True)
    return result


try:
    assert proof["source_sha"] == SHA and git("rev-parse", "HEAD").decode().strip() == SHA
    assert "PYTHONPATH" not in os.environ
    assert os.environ["DEEPVIZ_BROWSER_TESTS"] == "1"
    assert os.environ["MPLBACKEND"] == "Agg" and os.environ["PYTHONUTF8"] == "1"
    assert Path(os.environ["DEEPVIZ_BROWSER_DEPS"]).resolve() == ROOT
    assert not OUT.is_relative_to(ROOT)
    files = [REGRESSION, *AFFECTED, "python/deepviz/tests/v1_r3_g2_probe.cjs"]
    for name in ("engines", "render", "models", "normalize"):
        module = import_module("deepviz." + name)
        path = Path(module.__file__).resolve()
        assert path.is_relative_to(ROOT / "python/deepviz/src/deepviz"), str(path)
        files.append(path.relative_to(ROOT).as_posix())
    for relative in files:
        actual = (ROOT / relative).read_bytes()
        assert actual == git("show", f"{SHA}:{relative}"), relative
        proof["files"][relative] = {"sha256": hashlib.sha256(actual).hexdigest(), "bytes": len(actual)}
    runtime = ROOT / "node_modules/@antv/g2/dist/g2.min.js"
    assert hashlib.sha256(runtime.read_bytes()).hexdigest() == RUNTIME
    proof["runtime_sha256"] = RUNTIME
    proof["versions"] = {name: metadata.version(name) for name in ("pytest", "playwright", "pydantic", "matplotlib")}
    proof["node_versions"] = {name: json.loads((ROOT / "node_modules" / name / "package.json").read_text())["version"]
                               for name in ("playwright", "@antv/g2")}
    frozen_lock = json.loads(git("show", f"{SHA}:package-lock.json"))
    assert proof["versions"]["playwright"] == "1.65.2"
    assert proof["node_versions"]["playwright"] == frozen_lock["packages"]["node_modules/playwright"]["version"] == "1.65.1"
    assert proof["node_versions"]["@antv/g2"] == "5.4.8"
    proof["node"] = subprocess.check_output(["node", "--version"], text=True).strip()
    (OUT / "source-sha.txt").write_text(SHA + "\n", encoding="utf-8")
    for name, files, selector in (("regression", [REGRESSION], []), ("affected", AFFECTED, ["-k", "not echarts"])):
        args = [sys.executable, "-m", "pytest", "-q", *files, *selector, "-p", "no:cacheprovider",
                "--basetemp=" + str(OUT / f"{name}-{proof['run_id']}-{proof['run_attempt']}"),
                "--junitxml=" + str(OUT / f"{name}.xml")]
        result = run(name, args)
        assert result.returncode == 0, name
        xml = ET.parse(OUT / f"{name}.xml").getroot()
        cases = list(xml.iter("testcase"))
        observed = []
        for case in cases:
            assert case.find("failure") is None and case.find("error") is None
            skipped = case.find("skipped")
            if skipped is not None:
                assert skipped.get("type") == "pytest.xfail", case.attrib
            observed.append({"classname": case.get("classname"), "name": case.get("name"),
                             "expected_xfail": skipped is not None})
        key = lambda item: (item["classname"], item["name"])
        assert sorted(observed, key=key) == sorted(EXPECTED[name], key=key)
        assert len(cases) == (22 if name == "regression" else 52)
        assert sum(item["expected_xfail"] for item in observed) == (0 if name == "regression" else 1)
        if name == "regression":
            assert sum(case.get("name", "").startswith("test_native_ticks_") for case in cases) == 6
            assert sum(not case.get("name", "").startswith("test_native_ticks_") for case in cases) == 16
        proof[name] = {"cases": observed, "suites": [suite.attrib for suite in xml.iter("testsuite")]}
    for name, args in (
        ("ruff", [sys.executable, "-m", "ruff", "check", "python/deepviz/src/deepviz/engines.py", REGRESSION,
                  "python/deepviz/tests/test_v1_r3_g2_essentials.py"]),
        ("mypy", [sys.executable, "-m", "mypy", "python/deepviz/src/deepviz/engines.py"]),
    ):
        assert run(name, args).returncode == 0, name
    proof["chromium_versions"] = sorted({json.loads(path.read_text())["chromium"]
                                         for path in OUT.rglob("browser-observations.json")})
    assert proof["chromium_versions"], "No real Chromium observations retained"
    for relative, record in proof["files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == record["sha256"]
    assert git("diff", "--name-only") == b""
    assert git("rev-parse", "HEAD").decode().strip() == SHA
    proof["exit_code"] = 0
finally:
    proof["elapsed_seconds"] = perf_counter() - START
    (OUT / "provenance.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
