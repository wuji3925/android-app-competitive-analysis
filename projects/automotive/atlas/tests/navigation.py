"""Validate every route, preview, and safe export against the reviewed batch."""
from pathlib import Path
from hashlib import sha256
from PIL import Image
import json, re, zipfile

def payload(f):
    s=Path(f).read_text()
    return json.loads(s.split('id="data">',1)[1].split('</script>',1)[0])

owner=payload("dist/index.html")
local=payload("output/工作台.html")
safe=payload("dist/share.html")
assert Path("dist/share.html").read_bytes()==Path("output/可转发·去敏工作台.html").read_bytes()
assert not safe["media"]
# Ignore opaque hexadecimal entity keys when scanning rendered copy for phone numbers.
public_text=re.sub(r'\b[A-Z]-(?:X-)?[a-f0-9]{14}\b','',json.dumps(safe,ensure_ascii=False))
assert not re.search(r"竞品知识库|微信图片|github.com/wuji|/r07/|\.webp|data:image/(png|jpeg|webp)|(?<![0-9])1[3-9][0-9]{9}(?![0-9])",public_text)
assert len(local['media'])==len(owner['media'])==1036
index=json.loads(Path('.private/r07-540/index.json').read_text())
for i,(url,full,masked) in owner['media'].items():
    x=index[i]
    assert local['media'][i][:2]==['../../'+full.split('/projects/automotive/')[1]]*2
    assert full.endswith('/r07/screens/'+i+'.png') and masked==x['notification']
    p=Path("dist")/url
    assert sha256(p.read_bytes()).hexdigest()==x["preview"]
    with Image.open(p) as im:
        assert im.size[0]==540 and im.size[1] in (1138,1139)
        im.load()
assert {p.name for p in Path("dist/p").iterdir()}=={Path(m[0]).name for m in owner["media"].values()}
for payload in (safe,owner):
    nodes=payload['tree']
    ev,edges=[{e["id"]:e for e in payload["data"][k]} for k in ("evidence","edges")]
    assert len(nodes)==244 and len(set(p for n in nodes for p in n["pages"]))==233
    assert sum(bool(n['links']) for n in nodes)==150
    assert [n['col'] for n in nodes if n['root']]==[0,1,2,2,3,4]
    for k,n in enumerate(nodes):
        assert k==n['id']
        assert n['root'] or 0<=n['parent']<k
        for i in n['anchors']+([] if n['links'] else [n['code']]):
            assert ev[i]['screen'] in n['pages']
        for link in n['links']:
            a,b=edges[link]['evidence']
            assert ev[a]['screen'] in nodes[n['parent']]['pages'] and ev[b]['screen'] in n['pages']
print("244 occurrences, 233 groups, 150 recorded, 1036 reviewed images OK")
out=Path("output")
with zipfile.ZipFile(out/'鸿蒙智行·去敏分享包.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in ['可转发·去敏工作台.html','底部导航·去敏.svg','全景信息架构.svg','全景信息架构.png','信息架构.drawio']:
        z.write(out/name,name)
