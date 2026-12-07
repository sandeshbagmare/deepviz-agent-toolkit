"""One authorized reviewer run; no browser, capture, scale or retry logic."""

import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

SOURCE_SHA = "abd2daddebe48a9d3dcaea36b0459d9d33fa69df"
workspace = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
source = workspace / "source"
out = workspace / "qa-main-pr182-artifacts"
out.mkdir(exist_ok=False)
env = os.environ.copy()
env.pop("PYTHONPATH", None)
env.update(MPLBACKEND="Agg", PYTHONUTF8="1")
assert env["SOURCE_SHA"] == SOURCE_SHA
started = time.perf_counter()
records = []
suites = []


def save(name, value):
    (out / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def run(label, argv, required=True):
    began = time.perf_counter()
    entry = {"label": label, "argv": argv, "cwd": str(source),
             "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
             "environment": {key: env.get(key) for key in
                             ("PYTHONPATH", "MPLBACKEND", "PYTHONUTF8", "RUNNER_TEMP",
                              "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA", "SOURCE_SHA")}}
    log = out / (label + ".log")
    with log.open("wb") as stream:
        process = subprocess.Popen(argv, cwd=source, env=env, stdout=stream, stderr=subprocess.STDOUT)
        entry["pid"] = process.pid
        entry["exit_code"] = process.wait()
    entry.update(elapsed_seconds=time.perf_counter() - began,
                 stdout_path=log.name, stdout_sha256=hashlib.sha256(log.read_bytes()).hexdigest())
    records.append(entry)
    save("commands.json", records)
    print(json.dumps({key: entry[key] for key in ("label", "pid", "exit_code", "elapsed_seconds")}), flush=True)
    if required and entry["exit_code"] != 0:
        raise RuntimeError(f"{label} exited {entry['exit_code']}; preserved {log.name}")
    return entry


probe = r'''
import hashlib, importlib, importlib.metadata, json, os, platform, subprocess, sys
from pathlib import Path
from plotly.offline import get_plotlyjs, get_plotlyjs_version
root = Path.cwd().resolve()
sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
assert sha == os.environ['SOURCE_SHA']
assert 'PYTHONPATH' not in os.environ
for name in ('deepviz', 'deepviz.models', 'deepviz.engines', 'deepviz.render', 'deepviz.normalize'):
    importlib.import_module(name)
imports = {name: str(Path(module.__file__).resolve()) for name, module in sys.modules.copy().items()
           if (name == 'deepviz' or name.startswith('deepviz.')) and getattr(module, '__file__', None)}
assert imports and all(Path(path).is_relative_to(root / 'python/deepviz/src') for path in imports.values())
extra = ['pyproject.toml', 'package.json', 'package-lock.json', 'packages/deepviz/package.json',
         'python/deepviz/tests/test_v1_r2_native_heatmap_release.py',
         'python/deepviz/tests/test_r27_plotly_literal.py', 'python/deepviz/tests/test_backend_plotly.py',
         'python/deepviz/tests/test_n05_renderer_regressions.py', 'python/deepviz/tests/test_render.py',
         'tests/test_acceptance_matrix.py', 'tests/browser/v1-r2-native-heatmap-release.mjs']
files = sorted((root / 'python/deepviz/src').rglob('*.py')) + [root / path for path in extra]
hashes = {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
for path, digest in hashes.items():
    committed = subprocess.check_output(['git', 'show', sha + ':' + path])
    assert hashlib.sha256(committed).hexdigest() == digest, path
assert hashes['python/deepviz/src/deepviz/engines.py'] == 'ad68b6e77049a20fea196a29bf5b18be73ab963c3e98581a0d044b5233b2c24e'
assert hashes['python/deepviz/tests/test_r27_plotly_literal.py'] == '40cd59edd3e5a247d773a8d2b987a08e6547054ddd2f8baa35077b62a7843b98'
runtime = hashlib.sha256(get_plotlyjs().encode('utf-8')).hexdigest()
assert runtime == '3b6e15d45dbb7fca5bd2094291e961ddc5472cd887009e6009a56dab668d721f'
build = {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
         for path in sorted((root / 'packages/deepviz/dist').rglob('*')) if path.is_file()}
assert 'packages/deepviz/dist/index.js' in build and 'packages/deepviz/dist/chart-spec.schema.json' in build
save = {'sha': sha, 'tree': subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], text=True).strip(),
        'pid': os.getpid(), 'pid_kind': 'independent import probe, not pytest',
        'python': platform.python_version(), 'executable': sys.executable, 'platform': platform.platform(),
        'imports': imports, 'import_hashes': {name: hashlib.sha256(Path(path).read_bytes()).hexdigest() for name, path in imports.items()},
        'hashes': hashes, 'build_hashes': build, 'runtime': get_plotlyjs_version(), 'runtime_sha256': runtime,
        'packages': {name: importlib.metadata.version(name) for name in ('deepviz-agent-toolkit', 'plotly', 'pytest', 'ruff', 'mypy', 'pydantic', 'numpy')},
        'environment': {key: os.environ.get(key) for key in ('PYTHONPATH', 'MPLBACKEND', 'PYTHONUTF8')}}
Path(sys.argv[1]).write_text(json.dumps(save, indent=2) + '\n', encoding='utf-8')
'''


def suite(label, arguments, expected, deselected):
    junit = out / (label + ".xml")
    base = Path(env["RUNNER_TEMP"]) / f"aud-pr182-{label}-{env['GITHUB_RUN_ID']}-{env['GITHUB_RUN_ATTEMPT']}"
    argv = ["env", "-u", "PYTHONPATH", sys.executable, "-m", "pytest", "-q", "-rs", "--strict-markers",
            "-p", "no:cacheprovider", "--basetemp=" + str(base), "--junitxml=" + str(junit)] + arguments
    command = run(label, argv, required=False)
    if not junit.is_file():
        suites.append({"label": label, "error": "JUnit absent", "command_exit": command["exit_code"]})
        return
    xml = ET.parse(junit).getroot()
    nodes = list(xml.iter("testsuite"))
    cases = [{"classname": case.get("classname"), "name": case.get("name"), "seconds": float(case.get("time", "0")),
              "skipped": len(case.findall("skipped")), "failures": len(case.findall("failure")), "errors": len(case.findall("error"))}
             for case in xml.iter("testcase")]
    counts = {key: sum(int(node.get(key, "0")) for node in nodes) for key in ("tests", "failures", "errors", "skipped")}
    console = (out / command["stdout_path"]).read_text(encoding="utf-8")
    observed_deselected = sum(int(n) for n in re.findall(r"\b(\d+) deselected\b", console))
    passed = counts["tests"] - counts["failures"] - counts["errors"] - counts["skipped"]
    good = (command["exit_code"] == 0 and passed == expected and len(cases) == expected
            and counts == {"tests": expected, "failures": 0, "errors": 0, "skipped": 0}
            and observed_deselected == deselected)
    suites.append({"label": label, "counts": counts, "passed": passed,
                   "deselected": observed_deselected, "expected_passed": expected, "expected_deselected": deselected,
                   "junit_seconds": sum(float(node.get("time", "0")) for node in nodes), "cases": cases,
                   "junit_sha256": hashlib.sha256(junit.read_bytes()).hexdigest(), "valid": good})
    save("suite-summary.json", suites)


failure = None
try:
    run("source-sha", ["git", "rev-parse", "HEAD"])
    actual = (out / "source-sha.log").read_text().strip()
    assert actual == SOURCE_SHA
    (out / "tested-source-sha.txt").write_text(actual + "\n", encoding="utf-8")
    run("node-version", ["node", "--version"])
    run("npm-version", ["npm", "--version"])
    run("npm-ci", ["npm", "ci"])
    run("npm-build", ["npm", "run", "build"])
    run("editable-install", [sys.executable, "-m", "pip", "install", "-e", ".[dev]"])
    run("source-import-runtime-before", ["env", "-u", "PYTHONPATH", sys.executable, "-c", probe, str(out / "source-before.json")])
    run("ruff", [sys.executable, "-m", "ruff", "check", "python/deepviz/src/deepviz/engines.py",
                 "python/deepviz/tests/test_v1_r2_native_heatmap_release.py", "python/deepviz/tests/test_r27_plotly_literal.py"], required=False)
    run("mypy", [sys.executable, "-m", "mypy"], required=False)
    suite("focused", ["-m", "not integration", "python/deepviz/tests/test_v1_r2_native_heatmap_release.py"], 8, 1)
    suite("affected", ["python/deepviz/tests/test_backend_plotly.py",
                       "python/deepviz/tests/test_r27_plotly_literal.py::test_heatmap_text_axes_and_geo_hover_are_literal_with_numeric_values_intact",
                       "python/deepviz/tests/test_n05_renderer_regressions.py::test_heatmap_without_color_displays_reduced_cell_counts[plotly]",
                       "python/deepviz/tests/test_render.py::test_sparse_heatmap_does_not_expand_cartesian_product"], 13, 0)
    suite("acceptance", ["tests/test_acceptance_matrix.py", "-k", "plotly and heatmap"], 10, 1197)
    run("source-import-runtime-after", ["env", "-u", "PYTHONPATH", sys.executable, "-c", probe, str(out / "source-after.json")])
    before = json.loads((out / "source-before.json").read_text())
    after = json.loads((out / "source-after.json").read_text())
    for key in ("sha", "tree", "hashes", "build_hashes", "imports", "import_hashes", "runtime", "runtime_sha256"):
        assert before[key] == after[key], key
    run("tracked-source-unchanged", ["git", "diff", "--exit-code", "HEAD"])
    assert len(suites) == 3 and all(row.get("valid", False) for row in suites), "Focused count/outcome discrepancy"
    assert all(row["exit_code"] == 0 for row in records), "Command failure retained"
except Exception as exc:
    failure = f"{type(exc).__name__}: {exc}"
finally:
    save("result.json", {"source_sha": SOURCE_SHA, "workflow_sha": env.get("GITHUB_SHA"),
                         "run_id": env["GITHUB_RUN_ID"], "attempt": env["GITHUB_RUN_ATTEMPT"],
                         "runner_pid": os.getpid(), "elapsed_seconds": time.perf_counter() - started,
                         "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                         "passed": failure is None, "failure": failure, "suites": suites})
if failure:
    raise SystemExit(failure)
