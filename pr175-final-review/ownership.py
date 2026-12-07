"""Read-only stdlib ownership/source proof for R1 #175."""
import ast
import hashlib
import json
import subprocess
from pathlib import Path

root = Path('C:/Users/bagma/dv-v1/wt/R1-vega-line-legend-175')
out = Path(__file__).parent
path = 'python/deepviz/src/deepviz/engines.py'


def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def region(content):
    node = next(n for n in ast.parse(content).body if isinstance(n, ast.FunctionDef) and n.name == '_vega')
    lines = content.splitlines(keepends=True)
    return b''.join(lines[:node.lineno - 1]), b''.join(lines[node.lineno - 1:node.end_lineno]), b''.join(lines[node.end_lineno:])


base = git('rev-parse', 'origin/main').decode().strip()
head = git('rev-parse', 'HEAD').decode().strip()
before = git('show', f'{base}:{path}')
after = (root / path).read_bytes()
old_parts, new_parts = region(before), region(after)
assert old_parts[0] == new_parts[0] and old_parts[2] == new_parts[2]
dash_parts = region(git('show', f'e353173a826cab52bae81202ff3620e47f4f2beb:{path}'))
assert dash_parts[1] == old_parts[1]
changed = git('diff', '--name-only', base, head).decode().splitlines()
assert set(changed) == {path, 'python/deepviz/tests/test_v1_r1_line_legend.py'}
assert not git('status', '--porcelain').decode().strip()
proof = {'base': base, 'head': head, 'changed_paths': changed, 'outside_vega_bytes_unchanged': True,
         'baseline_vega_equals_q1_e353173_bytes': True,
         'base_engine_sha256': hashlib.sha256(before).hexdigest(),
         'head_engine_sha256': hashlib.sha256(after).hexdigest(),
         'base_vega_sha256': hashlib.sha256(old_parts[1]).hexdigest(),
         'head_vega_sha256': hashlib.sha256(new_parts[1]).hexdigest(),
         'test_sha256': hashlib.sha256((root / changed[1]).read_bytes()).hexdigest()}
(out / 'ownership-proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps(proof, indent=2))
