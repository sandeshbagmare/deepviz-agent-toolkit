"""Frozen public seven-suite replay, without the author's gallery/capture steps."""
from datetime import datetime, timezone
import base64
import hashlib
import importlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time
import traceback
import xml.etree.ElementTree as ET

SOURCE = 'c28d48057a063742b8d1d1a99e18a817cfe3d1b8'
FILES = [f'python/deepviz/tests/{name}.py' for name in (
    'test_v1_dash_visual_layout', 'test_v1_dash_integration', 'test_v1_dash_replay_regressions',
    'test_v1_dash_shell', 'test_n05_assets_and_replay', 'test_n09_dashboard_theme_regression',
    'test_n09_static_semantics', 'test_browser_acceptance', 'test_render',
)]
root = (Path(os.environ['GITHUB_WORKSPACE']) / 'source').resolve()
output = Path(os.environ['QA_OUTPUT']).resolve()
runner = Path(__file__).resolve().parents[2]
proof = {'source_sha': SOURCE, 'root': str(root), 'pid': os.getpid(), 'workflow_sha': os.environ['GITHUB_SHA'],
         'run_id': os.environ['GITHUB_RUN_ID'], 'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
          'author_focused_run': '47728879582', 'author_workflow_sha': 'd8203a98aef1c6016bbaf320ba8d11283624e5ef',
          'public_suites': FILES,
         'started_utc': datetime.now(timezone.utc).isoformat(), 'commands': [], 'selected': 0, 'deselected': 0,
         'xfails': 0, 'skipped_reports': 0, 'verdict': 'FAIL'}
started = time.perf_counter()
if sys.argv[1:] == ['--after-setup']:
    proof = json.loads((output / 'setup-provenance.json').read_text())
    started = proof.pop('setup_started_monotonic')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=root)


def manifest():
    assert git('rev-parse', 'HEAD').decode().strip() == SOURCE
    paths = git('ls-files', '-z', '--', 'python/deepviz/src', *FILES, 'pyproject.toml', 'package.json', 'package-lock.json', 'packages/deepviz/src', 'schemas', 'python/deepviz/tests/conftest.py').decode().split('\0')
    result = {}
    for relative in filter(None, paths):
        data = (root / relative).read_bytes()
        assert data == git('show', SOURCE + ':' + relative), relative
        result[relative] = hashlib.sha256(data).hexdigest()
    return result


def command(name, args):
    begin = time.perf_counter()
    with (output / (name + '.log')).open('wb') as stream:
        result = subprocess.run(args, cwd=root, stdout=stream, stderr=subprocess.STDOUT)
    proof['commands'].append({'name': name, 'argv': args, 'command': shlex.join(args), 'exit_code': result.returncode, 'wall_seconds': time.perf_counter() - begin})
    assert result.returncode == 0, name


def imports():
    result = {}
    for name, module in list(sys.modules.items()):
        if (name == 'deepviz' or name.startswith('deepviz.')) and getattr(module, '__file__', None):
            path = Path(module.__file__).resolve()
            assert path.is_relative_to(root / 'python/deepviz/src'), name
            relative = path.relative_to(root).as_posix()
            assert path.read_bytes() == git('show', SOURCE + ':' + relative)
            result[name] = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    assert all(name in result for name in ('deepviz', 'deepviz.render', 'deepviz.normalize', 'deepviz.engines', 'deepviz.models'))
    return result


try:
    assert 'PYTHONPATH' not in os.environ and sys.version_info[:2] == (3, 12)
    assert not output.is_relative_to(root)
    assert os.environ['SOURCE_SHA'] == SOURCE
    os.chdir(root)
    proof['source_tree'] = git('rev-parse', 'HEAD^{tree}').decode().strip()
    proof['runner_sha'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=runner, text=True).strip()
    assert proof['runner_sha'] == proof['workflow_sha']
    own_relative = Path(__file__).relative_to(runner).as_posix()
    assert Path(__file__).read_bytes() == subprocess.check_output(['git', 'show', proof['runner_sha'] + ':' + own_relative], cwd=runner)
    proof['runner_script_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    current_source = manifest()
    if 'source_before' in proof:
        assert proof['source_before'] == current_source
    else:
        proof['source_before'] = current_source
    # These setup commands and public test files are frozen from the author's final runner.
    if sys.argv[1:] != ['--after-setup']:
        for name, args in (
            ('npm-ci', ['npm', 'ci']), ('npm-build', ['npm', 'run', 'build']),
            ('pip-install', [sys.executable, '-m', 'pip', 'install', '-e', '.[dev,columnar]', 'playwright==1.65.2']),
            ('python-chromium', [sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium']),
            ('node-chromium', ['npx', 'playwright', 'install', 'chromium']),
        ):
            command(name, args)
        # Editable .pth hooks are read at interpreter startup, as in the frozen runner's
        # separate install and pytest steps. Start fresh before importing the package.
        proof['setup_started_monotonic'] = started
        (output / 'setup-provenance.json').write_text(json.dumps(proof, indent=2) + '\n')
        os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve()), '--after-setup'])
    proof['versions'] = {name: subprocess.check_output(args, text=True).strip() for name, args in {
        'python': [sys.executable, '--version'], 'node': ['node', '--version'], 'npm': ['npm', '--version'],
    }.items()}
    proof['python_dependencies'] = json.loads(subprocess.check_output([sys.executable, '-m', 'pip', 'list', '--format=json']))
    proof['node_dependencies'] = json.loads(subprocess.check_output(['npm', 'ls', '--depth=0', '--json']))
    proof['runtimes'] = {}
    for name, path in (('echarts', 'node_modules/echarts/dist/echarts.min.js'), ('antv', 'node_modules/@antv/g2/dist/g2.min.js')):
        data = (root / path).read_bytes()
        proof['runtimes'][name] = {'path': path, 'bytes': len(data), 'integrity': 'sha384-' + base64.b64encode(hashlib.sha384(data).digest()).decode()}
    for name in ('deepviz', 'deepviz.render', 'deepviz.normalize', 'deepviz.engines', 'deepviz.models'):
        importlib.import_module(name)
    import pytest
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        with playwright.chromium.launch() as browser:
            proof['chromium_version'] = browser.version
    proof['python_version_full'] = sys.version
    proof['pytest_version'] = pytest.__version__
    proof['imports_before'] = imports()
    command('ruff', [sys.executable, '-m', 'ruff', 'check', 'python/deepviz/src/deepviz/render.py',
                     'python/deepviz/src/deepviz/engines.py', 'python/deepviz/tests/test_browser_acceptance.py', *FILES[:7]])
    command('mypy', [sys.executable, '-m', 'mypy', 'python/deepviz/src/deepviz'])

    class CollectionProof:
        def pytest_deselected(self, items):
            proof['deselected'] += len(items)

        def pytest_collection_finish(self, session):
            proof['selected'] = len(session.items)
            proof['selected_nodeids'] = [item.nodeid for item in session.items]

        def pytest_runtest_logreport(self, report):
            proof['xfails'] += int(hasattr(report, 'wasxfail'))
            proof['skipped_reports'] += int(report.skipped)

    basetemp = tempfile.mkdtemp(prefix='pr165-pytest-', dir=os.environ['RUNNER_TEMP'])
    args = ['-q', '-p', 'no:cacheprovider', '--basetemp=' + basetemp, '--junitxml=' + str(output / 'focused.xml'), *FILES]
    proof['pytest_args'] = args
    proof['pytest_pid'] = os.getpid()
    begin = time.perf_counter()
    # Keep the original public assertions and pytest invocation flags unchanged.
    with (output / 'focused.log').open('w', encoding='utf-8') as stream:
        saved_stdout, saved_stderr = sys.stdout, sys.stderr
        try:
            sys.stdout = sys.stderr = stream
            proof['pytest_exit_code'] = int(pytest.main(args, plugins=[CollectionProof()]))
        finally:
            sys.stdout, sys.stderr = saved_stdout, saved_stderr
    proof['pytest_wall_seconds'] = time.perf_counter() - begin
    proof['imports_after'] = imports()
    assert all(proof['imports_after'][name] == value for name, value in proof['imports_before'].items())
    cases = list(ET.parse(output / 'focused.xml').getroot().iter('testcase'))
    proof['junit'] = {'testcases': len(cases), **{tag: sum(case.find(tag) is not None for case in cases) for tag in ('failure', 'error', 'skipped')}, 'sha256': hashlib.sha256((output / 'focused.xml').read_bytes()).hexdigest()}
    assert proof['pytest_exit_code'] == 0 and proof['selected'] == len(cases) and cases
    assert not proof['deselected'] and not proof['xfails'] and not proof['skipped_reports']
    assert not any(proof['junit'][tag] for tag in ('failure', 'error', 'skipped'))
    proof['verdict'] = 'PASS'
except Exception:
    (output / 'error.log').write_text(traceback.format_exc())
finally:
    try:
        proof['source_after'] = manifest()
        assert proof['source_before'] == proof['source_after']
        proof['source_unchanged'] = True
    except Exception:
        proof['source_unchanged'] = False
        proof['verdict'] = 'FAIL'
        (output / 'source-error.log').write_text(traceback.format_exc())
    proof['finished_utc'] = datetime.now(timezone.utc).isoformat()
    proof['total_wall_seconds'] = time.perf_counter() - started
    (output / 'provenance.json').write_text(json.dumps(proof, indent=2) + '\n')
print(json.dumps({key: proof.get(key) for key in ('source_sha', 'verdict', 'selected', 'deselected', 'pytest_exit_code', 'pytest_wall_seconds', 'source_unchanged')}))
raise SystemExit(0 if proof['verdict'] == 'PASS' else 1)
