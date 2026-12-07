"""Read original red/green SVG/manifests/PNGs without importing product code."""
import hashlib
import json
import re
import struct
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

started = time.perf_counter()
out = Path(__file__).parent
red = out / 'resolved-red/r1-line-legend-red-1'
green = out / 'resolved-green/r1-line-legend-green-1'
head = '9b1969edbe2c24f87ed808d0ac81ec5335a1edde'
root = Path('C:/Users/bagma/dv-v1/wt/R1-vega-line-legend-175')
SVG = '{http://www.w3.org/2000/svg}'


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


before, after = load(red / 'evidence.json'), load(green / 'evidence.json')
assert before['source_sha'] == 'db463383bd72cb75ac8ce4fbffd3fc71b1994f54'
assert after['source_sha'] == head
assert after['new_test_sha256'] == digest(root / 'python/deepviz/tests/test_v1_r1_resolved_line_legend.py')
for path, sha in after['source_hashes'].items():
    git_bytes = subprocess.check_output(['git', '-C', str(root), 'show', f'{head}:{path}'])
    assert hashlib.sha256(git_bytes).hexdigest() == sha
assert (green / 'exit-codes.txt').read_text().strip() == 'ruff=0 mypy=0 pytest=0'
assert (red / 'exit-codes.txt').read_text().strip() == 'ruff=0 mypy=0 pytest=1'
checks = []
for old, new in zip(before['items'], after['items'], strict=True):
    assert old['id'] == new['id']
    if 'literal' not in new['id']:
        for field in ('records', 'native_values', 'counts', 'domains', 'legend_labels', 'lines', 'points'):
            assert old[field] == new[field], (new['id'], field)
        checks.append({'id': new['id'], 'records_values_counts_order_lines_points_bytes_equal': True})
    tree = ET.parse(green / new['dir'] / 'chart.svg').getroot()
    assert new['glyph_matches_resolved_line']
    assert new['capture']['status'] == 'ok'
    assert not new['capture'].get('console_errors') and not new['capture'].get('page_errors')
    assert len(new['glyphs']) == len(new['lines']) == sum(map(len, new['domains']))
    panels = [element for element in tree.iter()
              if any(re.fullmatch(r'concat_\d+_group', token) for token in element.get('class', '').split())]
    assert len(panels) == 2
    for panel, identities in zip(panels, new['domains'], strict=True):
        legends = [element for element in panel.iter() if 'role-legend' in element.get('class', '').split()]
        assert len(legends) == 1
        symbols = [path for element in legends[0].iter() if 'role-legend-symbol' in element.get('class', '').split()
                   for path in element.iter(SVG + 'path')]
        for identity, glyph in zip(identities, symbols, strict=True):
            lines = [element for element in panel.iter(SVG + 'path')
                     if element.get('aria-roledescription') == 'line mark'
                     and element.get('aria-label', '').endswith('series: ' + identity)]
            assert len(lines) == 1
            for field in ('stroke', 'stroke-dasharray'):
                assert glyph.get(field, '') == lines[0].get(field, ''), (new['id'], identity, field)
    for name, sha in new['hashes'].items():
        assert digest(green / new['dir'] / name) == sha
for folder in (red, green):
    images = load(folder / 'published/image-provenance.json')
    assert len(images) == 12
    for relative, details in images.items():
        path = folder / relative
        assert path.read_bytes() == (folder / 'published' / relative).read_bytes()
        assert digest(path) == details['sha256']
        width, height = struct.unpack('>II', path.read_bytes()[16:24])
        assert [width, height] == details['dimensions'] and width <= 1600
        assert path.stat().st_size == details['bytes'] <= 300000
        assert not details['resized'] and not details['reencoded']
cases = list(ET.parse(green / 'tests.xml').getroot().iter('testcase'))
new_cases = [case for case in cases if 'test_v1_r1_resolved_line_legend' in case.get('classname', '')]
assert len(new_cases) == 13 and all(not list(case) for case in new_cases)
skips = [{'test': case.get('classname', '') + '.' + case.get('name', ''),
          'reason': case.find('skipped').get('message')} for case in cases if case.find('skipped') is not None]
assert len(cases) == 342 and len(skips) == 3
red_cases = list(ET.parse(red / 'tests.xml').getroot().iter('testcase'))
red_failures = [case.find('failure').get('message') for case in red_cases]
assert len(red_failures) == 13
assert sum('legend dash disagrees with resolved painted line' in message for message in red_failures) == 12
proof = {'source_sha': head, 'baseline_sha': before['source_sha'], 'frozen_pairs': checks,
         'literal_fixture_note': 'Unicode separators moved inside literal value before GREEN; not a frozen pair',
         'actual_svg_legend_matches_line_all_six': True, 'original_png_count': 24,
         'max_image_width': max(v['dimensions'][0] for d in (red, green)
                                for v in load(d / 'published/image-provenance.json').values()),
         'max_image_bytes': max(v['bytes'] for d in (red, green)
                                for v in load(d / 'published/image-provenance.json').values()),
         'resized': 0, 'reencoded': 0, 'passed': 339, 'skipped': skips,
         'all_new_13_executed': True, 'red_product_failures': 12, 'red_fixture_label_mismatch': 1,
         'elapsed_seconds': round(time.perf_counter() - started, 4)}
(out / 'resolved-comparison-proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps(proof, indent=2))
