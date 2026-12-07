"""Standard-library/Git-only checks of exact source and preserved review evidence."""
import ast
import hashlib
import json
import math
import struct
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

out = Path(__file__).parent
lead = out.parent
head = 'dec43d20fa7b035330e6a5e40bfba68fd6efda31'
base = 'd95bd95b0ad5c668b9a72b94a37f4a766a45c167'
author = next((lead/'r3-176-final-47732569216').iterdir())
before = next((lead/'r3-176-red-47729035939').iterdir())
fresh = out/'independent-rerun'
scores = [('Speed',82),('Reliability',91),('Comfort',64),('Safety',88),('Efficiency',73),('Price',55)]


def git(*args):
    return subprocess.check_output(['git',*args])


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def junit(path):
    root=ET.parse(path).getroot()
    cases=list(root.iter('testcase'))
    return {'path':str(path),'sha256':sha(path.read_bytes()),'suites':[s.attrib for s in root.iter('testsuite')],
            'cases':len(cases),'failures':sum(c.find('failure') is not None for c in cases),
            'errors':sum(c.find('error') is not None for c in cases),
            'skips':sum(c.find('skipped') is not None for c in cases),
            'identities':[(c.get('classname'),c.get('name')) for c in cases]}, cases


engine='python/deepviz/src/deepviz/engines.py'
old,new=git('show',base+':'+engine),git('show',head+':'+engine)
ot,nt=ast.parse(old.decode()),ast.parse(new.decode())
for tree in (ot,nt):
    tree.body=[node for node in tree.body if not isinstance(node,ast.FunctionDef) or node.name!='_antv']
assert ast.dump(ot)==ast.dump(nt)
def outside(raw):
    lines=raw.splitlines(keepends=True)
    tree=ast.parse(raw.decode())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_antv')
    return b''.join(lines[:node.lineno-1]),b''.join(lines[node.end_lineno:])
assert outside(old)==outside(new)
existing='python/deepviz/tests/test_v1_r3_g2_essentials.py'
ot,nt=ast.parse(git('show',base+':'+existing).decode()),ast.parse(git('show',head+':'+existing).decode())
for tree in (ot,nt):
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='test_radar_polygon_is_zero_based_and_axis_labels_are_horizontal')
    node.decorator_list=[]
assert ast.dump(ot)==ast.dump(nt), 'Existing test changed outside the granted decorator'
for path in ['python/deepviz/tests/test_browser_acceptance.py','python/deepviz/tests/v1_r3_g2_probe.cjs']:
    assert git('show',base+':'+path)==git('show',head+':'+path)
proof={'head':head,'base':base,'ownership':{'outside_antv_bytes_unchanged':True,
       'existing_essentials_except_decorator_unchanged':True,'shared_probe_and_browser_unchanged':True},
       'author_xml':{},'metrics':{},'opened_images':[]}
prov=load(author/'provenance.json')
assert prov['source_sha']==head and prov['import_sha256']==sha(new)
for path,digest in prov['source_hashes'].items():
    assert sha(git('show',head+':'+path))==digest,path
assert (author/'source-sha.txt').read_text().strip()==head
for label,folder in [('baseline',before),('final',author),
                     ('inset',next((lead/'r3-176-inset-47729754962').iterdir())),
                     ('ticks_red',next((lead/'r3-176-ticks-red-47730471597').iterdir()))]:
    proof['author_xml'][label]={}
    for name in ('layout.xml','original.xml'):
        record,_=junit(folder/name)
        proof['author_xml'][label][name]=record
fresh_proof=load(fresh/'provenance.json')
assert fresh_proof['source_sha']==head
assert fresh_proof['pid']==fresh_proof['pytest_pid']==fresh_proof['post_pid']
assert fresh_proof['before']==fresh_proof['after']
for path,digest in fresh_proof['before'].items():
    assert sha(git('show',head+':'+path))==digest,path
fresh_xml,cases=junit(fresh/'focused.xml')
assert fresh_xml['cases']==32 and fresh_xml['failures']==fresh_xml['errors']==fresh_xml['skips']==0
assert len(set(fresh_xml['identities']))==32
prior=set(proof['author_xml']['final']['layout.xml']['identities']+proof['author_xml']['final']['original.xml']['identities'])
assert prior==set(fresh_xml['identities'])
assert any(c.get('name')=='test_radar_polygon_is_zero_based_and_axis_labels_are_horizontal[radar-narrow]' for c in cases)
for name in ['component-axis.js.txt','runtime-layout.js.txt']:
    assert (author/name).read_bytes()==(fresh/name).read_bytes(),name
proof['fresh']={'junit':fresh_xml,'provenance':fresh_proof,'same32_identity_set':True,
                'installed_g2_axis_layout_sources_equal_author':True}


def lum(rgb):
    vals=[v/255 for v in rgb]
    vals=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in vals]
    return sum(a*b for a,b in zip(vals,[.2126,.7152,.0722]))


def contrast(text,background):
    def rgb(color):
        return [int(color[i:i+2],16) for i in (1,3,5)]
    fg,bg=rgb(text['fill']),rgb(background)
    a=text['opacity']
    painted=[round(a*f+(1-a)*b) for f,b in zip(fg,bg)]
    lo,hi=sorted((lum(painted),lum(bg)))
    return (hi+.05)/(lo+.05)


def disjoint(a,b):
    return a['x']+a['width']<=b['x'] or b['x']+b['width']<=a['x'] or a['y']+a['height']<=b['y'] or b['y']+b['height']<=a['y']


for theme in ('light','dark'):
    for width in (240,900):
        name=f'radar-{theme}-{width}'
        path,=author.glob('layout-tmp/r3-radar-layout0/'+name+'/*/radar-bounds.json')
        bp,=before.glob('layout-tmp/r3-radar-layout0/'+name+'/*/radar-bounds.json')
        fp,=fresh.glob('pytest-tmp/r3-radar-layout0/'+name+'/*/radar-bounds.json')
        scene,red,independent=load(path),load(bp),load(fp)
        assert scene==independent,name
        assert scene['source_sha256']==sha(new)
        assert scene['scales']['x']['domain']==[n for n,_ in scores]
        assert scene['scales']['y']['domain']==[0,100]
        assert [(d['_x'],d['_y']) for d in scene['native']['data']]==scores+scores[:1]
        json.dumps(scene['native'],allow_nan=False)
        for key in ('records','input_count','output_count','strategy'):
            assert load(path.parent/'manifest.json').get(key)==load(bp.parent/'manifest.json').get(key)
        for layer in ('texts','painted'):
            texts=[t for t in scene[layer] if t['text'].strip()]
            assert set(n for n,_ in scores)<={t['text'] for t in texts}
            for index,t in enumerate(texts):
                box=t['box']
                assert box['x']>=0 and box['y']>=0
                assert box['x']+box['width']<=scene['width'] and box['y']+box['height']<=scene['height']
                assert all(disjoint(box,u['box']) for u in texts[index+1:] if u['text']!=t['text'])
        assert all(p['opacity']==1 for p in scene['painted'] if p['text']!='score')
        assert [p['opacity'] for p in scene['painted'] if p['text']=='score']==[.9]
        polygon,=[m for m in scene['marks'] if len(m['points'])>=len(scores)]
        distances=[math.dist(p,scene['center']) for p in polygon['points'][:len(scores)]]
        ratioerror=max(abs(d/max(distances)-v/91) for d,(_,v) in zip(distances,scores))
        assert ratioerror<.03
        category=[p for p in scene['painted'] if p['text'] in {n for n,_ in scores}]
        metric={'scene_path':str(path),'fresh_scene_path':str(fp),'original_scene_exactly_equals_independent':True,
                'canvas':[scene['width'],scene['height']],'category_ink_xrange':[min(p['box']['x'] for p in category),max(p['box']['x']+p['box']['width'] for p in category)],
                'min_contrast':min(contrast(p,'#ffffff' if theme=='light' else '#171b26') for p in scene['painted']),
                'alphas':sorted({p['opacity'] for p in scene['painted']}),'max_radius_ratio_error':ratioerror,
                'painted_texts':[p['text'] for p in scene['painted']],
                'before_outside':[p for p in red['painted'] if p['box']['x']<0 or p['box']['x']+p['box']['width']>width],
                'images':{}}
        assert metric['min_contrast']>=4.5
        for filename in ('chart.png','browser.png'):
            image=path.parent/filename
            raw=image.read_bytes()
            assert raw==(fp.parent/filename).read_bytes(),(name,filename)
            if width==900:
                assert raw==(bp.parent/filename).read_bytes(),(name,filename)
            metric['images'][filename]={'path':str(image),'sha256':sha(raw),'bytes':len(raw),
                                       'dimensions':struct.unpack('>II',raw[16:24])}
            proof['opened_images'].append({'path':str(image),'kind':'final','opened_original':True})
            proof['opened_images'].append({'path':str(bp.parent/filename),'kind':'before','opened_original':True})
        info=load(path.parent/'browser-observations.json')
        assert info['readiness']=='fulfilled'
        assert not any(info[k] for k in ('page_errors','console_errors','unexpected_requests','render_error'))
        assert info['runtime']['sha256']=='7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412'
        proof['metrics'][name]=metric
normal=load(lead/'r3-176-pr178-ci/summary.json')
assert normal['head']==head
assert all(r['conclusion']=='success' for r in normal['runs'].values())
proof['normal_ci_receipt_read_only']=normal
proof['normal_ci_original_xml_read_only']={}
for version in ('3.11','3.12','3.13','3.14'):
    ci_folder=lead/'r3-176-pr178-ci'/('python-'+version+'-1')
    stamp,=ci_folder.rglob('source-sha.txt')
    assert stamp.read_text().strip()==head
    xml,=ci_folder.rglob('tests.xml')
    record,normal_cases=junit(xml)
    assert record['failures']==record['errors']==0
    passed=sum(all(c.find(s) is None for s in ('failure','error','skipped')) for c in normal_cases)
    assert passed==4825 and record['skips']==54
    oldradar=[c for c in normal_cases if c.get('name','').startswith('test_radar_polygon_is_zero_based_and_axis_labels_are_horizontal[')]
    assert len(oldradar)==2 and not any(c.find(s) is not None for c in oldradar for s in ('failure','error','skipped'))
    assert not any('xfail' in c.find('skipped').get('type','') for c in normal_cases if c.find('skipped') is not None)
    proof['normal_ci_original_xml_read_only'][version]={k:v for k,v in record.items() if k!='identities'}
(out/'verification.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
print('Source/ownership/unchanged-marker-body/probe and actual RED/final XML checked.')
print('Independent32 unique pass,zero skips; all imported/pre/post bytes match exact Git; samePID',fresh_proof['pid'])
for name,m in proof['metrics'].items():
    print(name,'contrast',round(m['min_contrast'],3),'inkX',m['category_ink_xrange'],'alpha',m['alphas'],
          'radius_ratio_error',round(m['max_radius_ratio_error'],9),'fresh PNG/scene identical')
