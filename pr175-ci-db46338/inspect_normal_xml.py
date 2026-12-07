"""Read real normal-suite XML counts and skip reasons using stdlib only."""
import collections
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

out = Path(__file__).parent
artifacts = out / 'normal-python312/artifacts'
head = 'db463383bd72cb75ac8ce4fbffd3fc71b1994f54'
assert (artifacts / 'source-sha.txt').read_text().strip() == head
root = ET.parse(artifacts / 'tests.xml').getroot()
cases = list(root.iter('testcase'))
skips, xfails = [], []
failed = []
for case in cases:
    item = {'test': f"{case.get('classname')}.{case.get('name')}"}
    skipped = case.find('skipped')
    if skipped is not None:
        item['reason'] = skipped.get('message')
        item['type'] = skipped.get('type')
        (xfails if skipped.get('type') == 'pytest.xfail' else skips).append(item)
    if case.find('failure') is not None or case.find('error') is not None:
        failed.append(item)
assert not failed and len(skips) == 46 and len(xfails) == 1
assert len(cases) - len(skips) - len(xfails) == 4840
new = [case for case in cases if 'test_v1_r1_line_legend' in case.get('classname', '')]
assert len(new) == 16 and all(case.find('skipped') is None for case in new)
proof = {'source_head': head, 'artifact': 'python-3.12-1',
         'tests_xml_sha256': hashlib.sha256((artifacts / 'tests.xml').read_bytes()).hexdigest(),
         'passed': 4840, 'skipped': 46, 'xfailed': 1, 'failures': failed,
         'new_r1_cases': len(new), 'skips': skips, 'expected_failures': xfails,
         'skip_reasons': dict(collections.Counter(s['reason'] for s in skips))}
(out / 'normal-skip-ledger.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: proof[key] for key in ('source_head', 'passed', 'skipped', 'xfailed', 'new_r1_cases',
                                            'skip_reasons', 'expected_failures')}, indent=2))
