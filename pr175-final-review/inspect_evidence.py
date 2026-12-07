"""Compare frozen before/after evidence using stdlib only; no product imports."""
import hashlib
import json
import struct
import time
import xml.etree.ElementTree as ET
from pathlib import Path

started = time.perf_counter()
out = Path(__file__).parent
before_root = out / 'red/r1-line-legend-red-1'
after_root = out / 'final-green/r1-line-legend-green-1'
before = json.loads((before_root / 'evidence.json').read_text())
after = json.loads((after_root / 'evidence.json').read_text())
assert before['source_sha'] == '2051136cd60e7864b7c66c4191b61a844af62b8d'
assert after['source_sha'] == 'db463383bd72cb75ac8ce4fbffd3fc71b1994f54'
assert len(before['items']) == 8 and len(after['items']) == 10
assert (before_root / 'fixtures.json').read_bytes() == (after_root / 'fixtures.json').read_bytes()
checks = []
for old, new in zip(before['items'], after['items'][:8], strict=True):
    assert old['id'] == new['id']
    for key in ('records', 'native_values', 'input_count', 'output_count', 'lines', 'points'):
        assert old[key] == new[key], (old['id'], key)
    assert old['legend_count'] == 2 and new['legend_count'] == 1
    identities = list(dict.fromkeys(r['series'] for r in new['records']))
    assert new['legend_labels'] == identities
    assert len(new['glyphs']) == len(identities)
    for glyph, line in zip(new['glyphs'], new['lines'], strict=True):
        assert glyph['stroke'] == line['stroke']
        assert glyph.get('stroke-dasharray', '') == line.get('stroke-dasharray', '')
        assert glyph['opacity'] == '1' and 'A' not in glyph['d'].upper()
    for current_root, current in ((before_root, old), (after_root, new)):
        svg = ET.parse(current_root / current['dir'] / 'chart.svg').getroot()
        legends = [e for e in svg.iter() if 'role-legend' in e.get('class', '').split()]
        assert len(legends) == current['legend_count']
        for name, digest in current['sha256'].items():
            assert hashlib.sha256((current_root / current['dir'] / name).read_bytes()).hexdigest() == digest
        capture = current['capture']
        assert capture['status'] == 'ok' and capture['overflow_x'] == 0
        assert not capture['console_errors'] and not capture['page_errors'] and not capture['failed_requests']
        assert capture['readiness'] == 'static-image'
    checks.append({'id': old['id'], 'records': len(new['records']), 'series': identities,
                   'before_legends': 2, 'after_legends': 1,
                   'unchanged': ['records', 'native_values', 'counts', 'line_paths_colors_dashes', 'point_coordinates_colors'],
                   'glyphs': new['glyphs']})
images = []
for phase, artifact_root in (('before', before_root), ('after', after_root)):
    provenance = json.loads((artifact_root / 'published/image-provenance.json').read_text())
    assert len(provenance) == (16 if phase == 'before' else 20)
    for relative, declared in provenance.items():
        original = (artifact_root / relative).read_bytes()
        published = (artifact_root / 'published' / relative).read_bytes()
        assert original == published
        assert hashlib.sha256(original).hexdigest() == declared['sha256']
        width, height = struct.unpack('>II', original[16:24])
        assert width <= 1600 and len(original) <= 300000
        assert [width, height] == declared['dimensions']
        assert not declared['resized'] and not declared['reencoded']
        images.append({'phase': phase, 'file': relative, **declared})
tests = ET.parse(after_root / 'tests.xml').getroot()
skips = [{'test': case.get('name'), 'reason': case.find('skipped').get('message')}
         for case in tests.iter('testcase') if case.find('skipped') is not None]
assert len(skips) == 3
new_cases = [case for case in tests.iter('testcase') if 'test_v1_r1_line_legend' in case.get('classname', '')]
assert len(new_cases) == 16
assert all(case.find('failure') is None and case.find('skipped') is None for case in new_cases)
proof = {'before_source': before['source_sha'], 'after_source': after['source_sha'],
         'fixtures_identical_bytes': True, 'case_count': len(checks), 'cases': checks,
         'new_tests_passed': len(new_cases), 'skips': skips,
         'dashboard_cases': [{'id': item['id'], 'legend_count': item['legend_count'], 'glyphs': item['glyphs']}
                             for item in after['items'][8:]],
         'images': images, 'image_count': len(images), 'resizes': 0, 'reencodes': 0,
         'max_image_width': max(i['dimensions'][0] for i in images),
         'max_image_bytes': max(i['bytes'] for i in images),
         'elapsed_seconds': round(time.perf_counter() - started, 4)}
assert all(item['legend_count'] == 2 for item in after['items'][8:])
(out / 'final-evidence-comparison.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: proof[key] for key in ('case_count', 'new_tests_passed', 'skips', 'image_count', 'resizes',
                                             'max_image_width', 'max_image_bytes', 'elapsed_seconds')}, indent=2))
