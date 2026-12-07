"""Bind a fresh pytest process to its exact historical checkout before/after."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

context = json.loads(Path(sys.argv[1]).read_text())
root = Path(context['root']).resolve()
output = Path(context['output'])
proof = {'pid': os.getpid(), 'python': sys.version, 'pytest_args': context['pytest_args'], 'selected': 0, 'deselected': 0, 'xfails': 0, 'verified': False, 'exit_code': 1}
started = time.perf_counter()


def imports():
    paths = {}
    source = root / 'python/deepviz/src'
    for name, module in list(sys.modules.items()):
        if (name == 'deepviz' or name.startswith('deepviz.')) and getattr(module, '__file__', None):
            path = Path(module.__file__).resolve()
            assert path.is_relative_to(source), 'Imported module escaped this source checkout'
            relative = path.relative_to(root).as_posix()
            data = path.read_bytes()
            committed = subprocess.check_output(['git', 'show', context['sha'] + ':' + relative], cwd=root)
            assert data == committed, 'Imported file differs from exact Git source'
            paths[name] = {'path': str(path), 'sha256': hashlib.sha256(data).hexdigest()}
    assert 'deepviz' in paths and 'deepviz.engines' in paths and 'deepviz.normalize' in paths
    return paths


try:
    assert 'PYTHONPATH' not in os.environ
    os.chdir(root)
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip() == context['sha']
    for name in ('deepviz', 'deepviz.engines', 'deepviz.normalize', 'deepviz.render', 'deepviz.models'):
        importlib.import_module(name)
    import pytest

    proof['pytest_version'] = pytest.__version__
    proof['imports_before'] = imports()

    class CollectionProof:
        def pytest_deselected(self, items):
            proof['deselected'] += len(items)

        def pytest_collection_finish(self, session):
            proof['selected'] = len(session.items)
            proof['selected_nodeids'] = [item.nodeid for item in session.items]
            assert context['label'] != 'r2' or not any(item.get_closest_marker('integration') for item in session.items)

        def pytest_runtest_logreport(self, report):
            if hasattr(report, 'wasxfail'):
                proof['xfails'] += 1

    proof['pytest_pid'] = os.getpid()
    proof['exit_code'] = int(pytest.main(context['pytest_args'], plugins=[CollectionProof()]))
    proof['imports_after'] = imports()
    assert all(proof['imports_after'][name] == item for name, item in proof['imports_before'].items())
    assert proof['xfails'] == 0
    proof['verified'] = True
except Exception:
    proof['exit_code'] = 1
    (output / 'python-import-error.log').write_text(traceback.format_exc())
finally:
    proof['wall_seconds'] = time.perf_counter() - started
    (output / 'python-import.json').write_text(json.dumps(proof, indent=2) + '\n')
raise SystemExit(proof['exit_code'])
