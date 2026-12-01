import json
from pathlib import Path

root=Path(r'C:\Users\bagma\dv-v1\out\Q1S-SOL\pr116')
report={}
for side in ('base','head'):
    results=json.loads((root/side/'shots/results.json').read_text())
    assert len(results)==20
    for r in results:
        assert not any(r.get(k) for k in ('error','rejected','renderErrors','console_errors','page_errors','failed_requests','external_requests')),r['id']
        if side=='head':
            theme='dark' if '-dark-' in r['id'] else 'light'
            for c in r['charts']:
                assert c['theme']==theme and c['width']==540 and c['height']==310
            for c in r['charts'][:2]:
                assert {x['region']:x['orders'] for x in c['records']} == dict(North=44,South=46,East=51,West=59)
            assert r['charts'][2]['aggregation']=='sum'
    report[side]={'captures':len(results),'browser_errors':0,'values':results[0]['charts']}
old=Path(r'C:\Users\bagma\dv-v1\out\Q1S\ts')
for side,sha in [('base','95859200'),('head','a90680c4')]:
    results=json.loads((old/f'pr116-{side}-{sha}'/'shoot/results.json').read_text())
    assert len(results)==20
    assert not any(any(r.get(k) for k in ('error','rejected','ready','console_errors','page_errors','failed_requests','external_requests')) for r in results)
    report[side]['preserved_q1_captures']=len(results)
(root/'verified.json').write_text(json.dumps(report,indent=2))
print('PASS:40 fresh dashboard captures,20 head value/theme/grid oracles,40 preserved Q1 dashboard captures; zero browser errors')
