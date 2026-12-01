"""Independent PR118 stat comparison; base stat rejection plus explicit table control."""
import json
import subprocess
import sys
from pathlib import Path

wt, out, side = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(wt / 'python/deepviz/src'))
sys.path.insert(0, r'C:\Users\bagma\dv-v1\out\CORE\baseline')
from cases import orders
import deepviz
from deepviz.render import render

assert Path(deepviz.__file__).is_relative_to(wt)
rows = orders()
expected = round(sum(r['revenue'] for r in rows), 2)
sha = subprocess.check_output(['git', '-C', str(wt), 'rev-parse', 'HEAD'], text=True).strip()
out.mkdir(parents=True, exist_ok=False)
items, rejected, checks = [], [], []
for engine in ('matplotlib','plotly','vega','echarts','antv'):
    for theme in ('light','dark'):
        for size, width in (('spec',640),('narrow',240)):
            cid=f'{engine}-stat-{theme}-{size}'
            spec=dict(kind='stat', y='revenue',title='Total revenue (stat)',theme=theme,width=width,height=400)
            if side == 'base':
                try:
                    render(rows,spec,engine,out / f'{cid}-unsupported')
                except Exception as error:
                    rejected.append(dict(id=cid,error=f'{type(error).__name__}: {error}'))
                else:
                    raise AssertionError('Base unexpectedly supports stat')
                spec['kind']='table'
                artifact=render([{'revenue':expected}],spec,engine,out / cid)
            else:
                artifact=render(rows,spec,engine,out / cid)
            folder=Path(artifact.paths[0]).parent
            native=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
            c=native['charts'][0]
            assert c['records'] == [{'revenue':expected}], (cid,c['records'])
            assert c['rendered_kind'] == 'table', (cid,c['rendered_kind'])
            if side == 'head':
                assert artifact.input_count == 800
                assert any('stat is rendered as table' in w for w in artifact.warnings)
            checks.append(dict(id=cid,records=c['records'],input_count=artifact.input_count,
                               requested_kind=c['requested_kind'],rendered_kind=c['rendered_kind'],
                               warnings=artifact.warnings))
            items.append(dict(id=cid,engine=engine,kind='stat',theme=theme,size=size,width=width,
                              spec=spec,dir=cid,files=[Path(p).name for p in artifact.paths],oracle=['ok']))
(out/'renders.json').write_text(json.dumps(dict(source_commit=sha,items=items),indent=2),encoding='utf-8')
(out/'oracle.json').write_text(json.dumps(dict(source_commit=sha,expected=expected,checks=checks,
                                             unsupported=rejected),indent=2),encoding='utf-8')
print(json.dumps(dict(side=side,sha=sha,expected=expected,renders=len(items),unsupported=len(rejected),
                      import_path=deepviz.__file__)))
