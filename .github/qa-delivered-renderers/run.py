"""One fixed focused cohort on each of three historical actual-main sources."""
from datetime import datetime, timezone
import hashlib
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

SOURCES = {
    'r1': (164, 'b7db552400acdb4c526f6f6dd86827c047bf7c8b', '294ae247fef2707c4753eaadc15790cc4ffddd4b', 'd99d601c17caca12157295a59af238ac15ec6f9b', [f'python/deepviz/tests/test_v1_r1_{name}.py' for name in ('area_colors', 'static_readability', 'temporal_precision', 'violin_without_x')]),
    'ts': (163, 'd5dc94d8fbdd1395ffb0efed03c4c779ff43d46b', '36a26e35bb1457d067ab4335dceea52642b8cf4d', 'b18c3a160012ceecc111ca1f54486dc2b2e8166f', ['packages/deepviz/test/' + 'v1-ts-release-parity.test.mjs']),
    'r2': (162, '57ff49b02116a73b9dddbc973d0289ff01298820', 'af9f755689e7a54231b74040189accebb6109112', '4ae9642a6362838e438720c4ebc4ca6088e44504', [f'python/deepviz/tests/test_v1_r2_{name}.py' for name in ('radar_duplicates', 'release_blockers', 'review_coverage', 'visual_fix')]),
}


def main(label):
    number, sha, approved, tree, files = SOURCES[label]
    root = (Path(os.environ['GITHUB_WORKSPACE']) / ('source-' + label)).resolve()
    output = Path(os.environ['QA_OUTPUT']) / label
    output.mkdir(exist_ok=False)
    env = os.environ.copy()
    for key in ('PYTHONPATH', 'DEEPVIZ_BROWSER_TESTS', 'DEEPVIZ_BROWSER_DEPS', 'NODE_OPTIONS'):
        env.pop(key, None)
    started = time.perf_counter()
    proof = {'pr': number, 'label': label, 'requested_source_sha': sha, 'approved_head': approved, 'expected_tree': tree, 'root': str(root), 'workflow_sha': os.environ['GITHUB_SHA'], 'run_id': os.environ['GITHUB_RUN_ID'], 'run_attempt': os.environ['GITHUB_RUN_ATTEMPT'], 'started_utc': datetime.now(timezone.utc).isoformat(), 'commands': [], 'verdict': 'FAIL'}

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root)

    def manifest():
        assert git('rev-parse', 'HEAD').decode().strip() == sha
        assert git('rev-parse', 'HEAD^{tree}').decode().strip() == tree
        paths = git('ls-files', '-z', '--', 'python/deepviz/src', 'packages/deepviz/src', *files, 'pyproject.toml', 'package.json', 'package-lock.json', 'packages/deepviz/package.json').decode().split('\0')
        result = {}
        for relative in filter(None, paths):
            data = (root / relative).read_bytes()
            assert data == git('show', sha + ':' + relative), 'Tracked source byte drift: ' + relative
            result[relative] = hashlib.sha256(data).hexdigest()
        return result

    def command(name, args, *, capture_json=False):
        begin = time.perf_counter()
        logfile = output / (name + '.log')
        with logfile.open('wb') as stream:
            result = subprocess.run(args, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
        proof['commands'].append({'name': name, 'argv': args, 'command': shlex.join(args), 'cwd': str(root), 'exit_code': result.returncode, 'wall_seconds': time.perf_counter() - begin, 'log': logfile.name})
        assert result.returncode == 0, name + ' exited nonzero; preserve original log'
        if capture_json:
            return json.loads(logfile.read_text())

    try:
        assert 'PYTHONPATH' not in os.environ and sys.version_info[:2] == (3, 12)
        assert not output.resolve().is_relative_to(root)
        runner = Path(__file__).resolve().parents[2]
        proof['runner_sha'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=runner, text=True).strip()
        assert proof['runner_sha'] == proof['workflow_sha']
        proof['runner_files'] = {}
        for path in Path(__file__).parent.iterdir():
            if path.suffix in ('.py', '.mjs'):
                relative = path.relative_to(runner).as_posix()
                data = path.read_bytes()
                assert data == subprocess.check_output(['git', 'show', proof['runner_sha'] + ':' + relative], cwd=runner)
                proof['runner_files'][relative] = hashlib.sha256(data).hexdigest()
        proof['source_sha'] = git('rev-parse', 'HEAD').decode().strip()
        proof['source_tree'] = git('rev-parse', 'HEAD^{tree}').decode().strip()
        proof['source_before'] = manifest()
        proof['tools'] = {name: subprocess.check_output(args, env=env, text=True).strip() for name, args in {'python': [sys.executable, '--version'], 'node': ['node', '--version'], 'npm': ['npm', '--version']}.items()}
        assert proof['tools']['node'].startswith('v22.')
        command('npm-ci', ['npm', 'ci'])
        command('npm-build', ['npm', 'run', 'build'])
        proof['node_dependencies'] = command('npm-dependency-versions', ['npm', 'ls', '--depth=0', '--json'], capture_json=True)
        if label == 'ts':
            env['RENDERER_ROOT'] = str(root)
            env['RENDERER_OUTPUT'] = str(output)
            guard = Path(__file__).with_name('ts-guard.mjs').resolve()
            env['NODE_OPTIONS'] = '--import=' + str(guard)
            args = ['node', '--test', '--test-reporter=tap', '--test-reporter-destination=stdout', '--test-reporter=junit', '--test-reporter-destination=' + str(output / 'junit.xml'), files[0]]
            command('focused-tests', args)
            guards = [json.loads(path.read_text()) for path in sorted(output.glob('node-import-*.json'))]
            assert guards and all(item['verified'] for item in guards)
            assert any(item['test_child'] for item in guards), 'Missing import proof from actual test subprocess'
            proof['import_proof'] = guards
        else:
            venv = Path(tempfile.mkdtemp(prefix='renderer-venv-' + label + '-', dir=os.environ['RUNNER_TEMP']))
            command('create-venv', [sys.executable, '-m', 'venv', str(venv)])
            python = str(venv / 'bin/python')
            command('install-dev', [python, '-m', 'pip', 'install', '-e', '.[dev]'])
            proof['python_dependencies'] = command('python-dependency-versions', [python, '-m', 'pip', 'list', '--format=json'], capture_json=True)
            basetemp = tempfile.mkdtemp(prefix='renderer-pytest-' + label + '-', dir=os.environ['RUNNER_TEMP'])
            args = ['-q', '--strict-markers', *files]
            if label == 'r2':
                args += ['-m', 'not integration']
            args += ['--basetemp', basetemp, '-p', 'no:cacheprovider', '-o', 'xfail_strict=true', '--junitxml=' + str(output / 'junit.xml')]
            context = {'root': str(root), 'output': str(output), 'sha': sha, 'label': label, 'pytest_args': args}
            context_path = output / 'context.json'
            context_path.write_text(json.dumps(context, indent=2) + '\n')
            command('focused-tests', [python, str(Path(__file__).with_name('bound.py').resolve()), str(context_path)])
            proof['import_proof'] = json.loads((output / 'python-import.json').read_text())
            assert proof['import_proof']['verified']
        junit = ET.parse(output / 'junit.xml').getroot()
        cases = list(junit.iter('testcase'))
        counts = {tag: len(list(junit.iter(tag))) for tag in ('failure', 'error', 'skipped')}
        assert cases and not any(counts.values()), 'JUnit has absent/failed/errored/skipped cases'
        if label != 'ts':
            classes = {path.removesuffix('.py').replace('/', '.') for path in files}
            assert all(case.get('classname') in classes for case in cases)
            child = proof['import_proof']
            assert child['selected'] == len(cases) and child['xfails'] == 0
            proof['selected'] = child['selected']
            proof['deselected'] = child['deselected']
        else:
            proof['selected'] = len(cases)
            proof['deselected'] = 0
        proof['junit'] = {'testcases': len(cases), **counts, 'sha256': hashlib.sha256((output / 'junit.xml').read_bytes()).hexdigest(), 'cases': [dict(case.attrib) for case in cases]}
        proof['verdict'] = 'PASS'
    except Exception as error:
        proof['failure_type'] = type(error).__name__
        (output / 'error.log').write_text(traceback.format_exc())
    finally:
        try:
            proof['source_after'] = manifest()
            assert proof['source_after'] == proof['source_before']
            proof['source_unchanged'] = True
        except Exception:
            proof['source_unchanged'] = False
            proof['verdict'] = 'FAIL'
            (output / 'source-error.log').write_text(traceback.format_exc())
        proof['finished_utc'] = datetime.now(timezone.utc).isoformat()
        proof['wall_seconds'] = time.perf_counter() - started
        (output / 'provenance.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({key: proof.get(key) for key in ('pr', 'source_sha', 'verdict', 'selected', 'deselected', 'source_unchanged', 'wall_seconds')}))
    return 0 if proof['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
