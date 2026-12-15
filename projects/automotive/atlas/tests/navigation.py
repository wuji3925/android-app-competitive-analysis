"""Read-only provenance checks and allowlist packaging. Run from atlas/."""
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree
from collections import Counter
import json, re, csv, zipfile
out=Path('output')
def payload(name):
    return json.loads((out/name).read_text().split('id="data">',1)[1].split('</script>',1)[0])

local=payload("工作台.html")
safe=payload("可转发·去敏工作台.html")
package=Path('../竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261215')
def rows(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
db=local['data']
ev,states,edges=[{v['id']:v for v in db[k]} for k in ('evidence','states','edges')]
assert len(local['media'])==1036
for i,(url,full,mask) in local['media'].items():
    assert url==full and url.endswith('/r07/screens/'+i+'.png')
assert sum(x[2] for x in local['media'].values())==33
assert not safe['media']
raw={}
for batch in ['r03','r06']:
    for row in rows(package/batch/'routes.csv'):
        raw[row['id']]=(batch,re.findall(r'E\d+',row['evidence']),row['action'])
assert len(raw)==len(edges)==634
for key,(batch,pair,action) in raw.items():
    t=edges[key]
    assert pair==t['evidence'] and batch==t['revision'] and action==t['action'], key
    assert all(ev[i]['role']==t['condition'] for i in pair)
    assert [ev[i]['state'] for i in pair]==[t['source'],t['target']]
new04={r['id'] for r in rows(package/'r04/evidence.csv') if r['revision']=='r04'}
for b,scope in local['routes'].items():
    items={n['entryId']:n for n in scope['items']}
    assert len(items)==len(scope['items'])
    assert [t['slot'] for t in scope['items'][:5]]==list(range(5))
    assert [t['label'] for t in scope['items'][:5]]==['发现','精选','爱车' if b=='r06' else '购车','服务','我的']
    assert all(t['status']=='待补' for t in scope['items'][:5] if b=='r04' and t['slot']!=2)
    for n in items.values():
        assert n['batch']==b and n['role']==scope['role']
        for i in n['frames']:
            e=ev[i]
            assert e['role']==scope['role'] and e['version']=='3.0.4.260' and e['platform']=='Android'
            assert any('/'+b+'/screens/' in a for a in e['aliases'])
            if b=='r04':assert i in new04
        if n['status']=='实录':
            parent=items[n['parentId']]
            assert n['sourcePageId']==parent['pageId'] and n['steps']
            assert n['sourceStateId']==edges[n['steps'][0]]['source']
            assert n['stateId']==edges[n['steps'][-1]]['target']
            for key in n['steps']+n.get('repeats',[]):
                assert raw[key][0]==b and edges[key]['direction']!='返回'
                assert set(raw[key][1])<=set(n['frames'])
            for a,c in zip(n['steps'],n['steps'][1:]):
                assert edges[a]['target']==edges[c]['source']
        if n['status']=='归属待核':assert not n['parentId'] and not n['steps']
        for ret in n['returns']:
            assert edges[ret['id']]['direction']=='返回' and raw[ret['id']][0]==b
    print(b,len(items),Counter(t['status'] for t in items.values()))
    if b=='r03':
        a,c=items['r03-66'],items['r03-145']
        assert a['pageId']==c['pageId']!=items['r03-202']['pageId']
        assert a['steps']==['T24'] and c['steps']==['T62']
        assert [x['id'] for x in a['returns']]==['T25'] and [x['id'] for x in c['returns']]==['T63']
        assert items['r03-203']['returns'][0]['id']=='T22'
    if b=='r06':
        assert items['r06-145']['status']=='归属待核'
        assert items['r06-203']['pageId']==items['r06-202']['pageId']
        assert items['r06-205']['pageId']==items['r06-204']['pageId']
        for i in range(1545,1560):
            assert raw['T'+str(i)][:2]==('r06',['E'+str(i-1),'E'+str(i)])
        assert all(not items['r06-'+str(i)]['returns'] for i in range(202,206))
for start,control,end,key in [('S1794','预约试驾','S1841','r06-145'),('S1897','了解新车','S1900','r06-103')]:
    item=next(x for x in local['routes']['r06']['items'] if x['entryId']==key)
    assert item['stateId']==end and item['trigger']==control and item['status']=='归属待核'
    assert control in states[start]['controls']
    for state in (start,end):
        record=ev[state.replace('S','E')]
        assert record['state']==state and record['revision']=='r06' and record['role']==item['role']
files=['可转发·去敏工作台.html','页面架构.json','导航待补证.csv']+['五栏全景-'+b+'.svg' for b in local['routes']]
files+=['页面导图-'+b+'.svg' for b in local['routes']]
for f in files:
    txt=(out/f).read_text()
    if f.endswith('.svg'):ElementTree.fromstring(txt)
    if f.endswith('.html'):txt=json.dumps(safe,ensure_ascii=False)
    assert not re.search(r'竞品知识库|/Users/|微信图片|github.com|/r07/|\.webp|data:image/(png|jpeg|webp)|(?<![a-z0-9])1[3-9]\d{9}(?![a-z0-9])|[a-f0-9]{64}',txt),f
with zipfile.ZipFile(out/'鸿蒙智行·去敏分享包.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in files:z.write(out/f,f)
print('634 source events, return directions, all route scopes and 9 sanitized files passed')
