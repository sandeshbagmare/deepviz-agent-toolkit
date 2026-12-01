"""Read existing render results and correct artifact subfolder metadata only."""
import json
from pathlib import Path

root=Path(r'C:\Users\bagma\dv-v1\out\Q1S-SOL\pr118')
for side in ('base','head'):
    out=root/side
    data=json.loads((out/'renders.json').read_text(encoding='utf-8'))
    for item in data['items']:
        matches=list((out/item['id']).glob('*/manifest.json'))
        assert len(matches)==1,(side,item['id'],len(matches))
        item['dir']=matches[0].parent.relative_to(out).as_posix()
    (out/'renders.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(side,len(data['items']),'artifact paths verified')
