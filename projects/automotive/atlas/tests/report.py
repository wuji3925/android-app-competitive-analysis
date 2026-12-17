"""Compare the read-only brief with the frozen directory, archived operations and both CSVs."""
import csv
from xml.etree import ElementTree as ET
import json
import re
from pathlib import Path

out = Path("output")
base = Path("../竞品知识库/鸿蒙智行/versions/3.0.4.260")
package = base / "packages/HIMA-20261215"


def payload(file, key):
    return json.loads(file.read_text().split(f'id="{key}">')[1].split("</script>")[0])


def read(file):
    with file.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


brief = payload(out / "汇报版.html", "brief")
work = payload(out / "工作台.html", "data")
frozen = payload(base / "atlas/v6/site/share.html", "data")
entries = read(out / "汇报证据明细.csv")
pending = read(out / "导航待补证.csv")
events = {r["id"]: (k, re.findall(r"E[0-9]+", r["evidence"]))
          for k in ("r06", "r03") for r in read(package / k / "routes.csv")}
assert len(events) == 634
frame = {e["id"]: e["state"] for e in work["data"]["evidence"]}
for name, text in brief["files"].items():
    assert text.encode() == (out / name).read_bytes()
assert len(entries) == len(set(t["入口ID"] for t in entries)) == 354
for k, expected in {"r06": (7,119,133,131,2), "r03": (103,103,1,1,0), "r04": (1,34,39,39,0)}.items():
    rows = {r["入口ID"]: r for r in entries if r["采样"] == k}
    orig = {n["entryId"]:n for n in work["routes"][k]["items"]}
    public = {n["entryId"]:n for n in frozen["routes"][k]["items"]}
    detail = {n["entryId"]:n for n in brief["batches"][k]["rows"]}
    diagram = ET.parse(out / f"全量页面架构-{k}.svg")
    attrs = [node.attrib for node in diagram.iter()]
    assert sorted(a["data-entry"] for a in attrs if "data-entry" in a) == sorted(orig)
    links = sorted((a["data-source"], a["data-target"]) for a in attrs if "data-source" in a)
    assert links == sorted((n["parentId"], uid) for uid,n in detail.items() if n.get("parentId"))
    assert all(detail[uid]["source"] and detail[uid]["events"] for _,uid in links)
    print(k, len(detail), "entries,", len(links), "observed edges")
    assert orig.keys() == public.keys() == detail.keys() == rows.keys()
    gaps = {t["入口ID"] for t in pending if t["采样"] == k and t["缺口"] in
            ["缺入口点击前后帧","已录局部，缺上游连续入口"]}
    assert gaps == {uid for uid,r in rows.items() if r["已见画面"]=="是" and r["首页逐边可追溯"]=="否"}
    seen, traced = set(), set()
    for uid, n in orig.items():
        d, r = detail[uid], rows[uid]
        for field in ("label","pageId","stateId","kind","status","parentId","slot"):
            assert public[uid][field] == n[field] == d[field]
        assert (n["stateId"] or "") == r["状态ID"]
        assert (n["pageId"] or "") == r["页面ID"]
        assert bool(n["steps"]) == d["source"] == (r["来源入口已证实"]=="是")
        assert bool(n["returns"]) == bool(d["back"]) == (r["实际返回"]!="未录到")
        assert bool(n["stateId"]) == (r["已见画面"] == "是")
        if n["stateId"]:
            assert frame[r["目标帧"]] == n["stateId"]
        t = n
        while t["parentId"]:
            assert t["steps"]
            t = orig[t["parentId"]]
        assert (t["status"]=="首页可见") == d["traced"] == (r["首页逐边可追溯"]=="是")
        if n["kind"] in ["首页","页面","网页"] and n["stateId"] and n["pageId"]:
            seen.add(n["pageId"])
            if d["traced"]:
                traced.add(n["pageId"])
        assert r["操作编号"].split() == [e["id"] for e in d["events"]]
        for e in d["events"]:
            assert events[e["id"]] == (k, e["frames"])
            assert [e["before"],e["after"]] == [frame[f] for f in e["frames"]]
    counts = (len(traced),len(seen),len(gaps),sum(r["核查分类"]=="缺来源或上游" for r in rows.values()),sum(r["核查分类"]=="仅录到中段" for r in rows.values()))
    assert counts == expected, counts
    print(k,counts)
    if k == "r06":
        assert [e["id"] for i in range(202,206) for e in detail[f"r06-{i}"]["events"]] == ["T"+str(i) for i in range(1545,1560)]
        assert {r for r in gaps if detail[r]["source"]} == {"r06-113","r06-114"}
        assert all(not detail[i]["events"] for i in ["r06-112","r06-145","r06-103"])
        assert not any(pair[0]=="r06" and set(pair[1]) & {"E1404","E1409","E1794","E1841","E1897","E1900"} for pair in events.values())
    if k == "r03":
        a,b = detail["r03-66"],detail["r03-145"]
        assert a["pageId"]==b["pageId"] and a["entryId"]!=b["entryId"]
        assert [e["id"] for row in (a,b) for e in row["events"]] == ["T24","T25","T62","T63"]
        assert [a["back"],b["back"]]==["T25 购车","T63 服务"]
assert len(read(out / "优先补证清单.csv"))==len(brief["jobs"])==15
assert not re.search(r"竞品知识库|/Users/|微信图片|github.com|/r07/|\.(webp|png|jpg)|data:image|(?<!\w)1[3-9]\d{9}(?!\w)|[a-f0-9]{64}", (out / "汇报版.html").read_text())
print("354 entries, 634 source events, frozen v6, CSV lists and no-media scan OK")

# Page-level review is separate from the frozen entry ledger.
books = json.loads((out / "页面框架.json").read_text())
assert books == brief["books"]
gallery = {r["id"]:r["revisions"].split() for r in read(package / "r07/manifest.csv")}
assert len(gallery) == 1036
table = read(out / "页面主表.csv")
previous = payload(base / "atlas/v13/site/report.html", "brief")
assert previous["batches"] == brief["batches"]
assert len(table) == 264
covered = set()
for k, total, levels in [("r03",106,[5,35,49,17]),("r06",123,[5,1,1,0]),("r04",35,[1,0,0,0])]:
    m = books[k]
    pages = {p["id"]:p for p in m["pages"]}
    assert len(pages)==len(m["pages"])==total
    assert [sum(p["level"]==j for p in pages.values()) for j in range(1,5)] == levels
    assert sorted(pages)==sorted(x["pageId"] for x in table if x["样本"]==k)
    attrs = [e.attrib for e in ET.parse(out / f"页面层级-{k}.svg").iter()]
    assert set(pages)=={a['data-pid'] for a in attrs if 'data-pid' in a}
    assert not any('data-ref' in a for a in attrs)
    assert '另见' not in (out / f"页面层级-{k}.svg").read_text()
    assert [c['label'] for c in m['channels']]==['推荐','动态','广场']
    assert all(c['id']!='v9' for c in m['channels'])
    edges = {(a["data-from"],a["data-to"]) for a in attrs if 'data-from' in a}
    assert edges == {(v["from"],p["id"]) for p in pages.values() for v in p["visits"] if v.get("from")}
    states = m["unassigned"]+[s for p in pages.values() for s in p["states"]]
    indexed = {f for n in m["pages"]+m["excluded"]+states for f in n['frames']}
    assert indexed=={key for key,rev in gallery.items() if k in rev and not (k=="r04" and "r03" in rev)}
    assert len(indexed)==m["frameCount"]
    covered.update(indexed)
    before = {p['id']: p for p in previous['books'][k]['pages']}
    assert set(before) == set(pages)
    exported = {row["pageId"]: row for row in table if row["样本"] == k}
    assert sorted(p["review"]["sequence"] for p in pages.values()) == list(range(total))
    for pid, p in pages.items():
        r = p["review"]
        assert p['order'] and p['areas'] and r["task"]
        assert set(p["children"]) == set(before[pid]["children"])
        assert p["visits"] == before[pid]["visits"]
        seen = set(p["frames"]).union(*(s["frames"] for s in p["states"]))
        assert set(r["observed"]) == seen
        assert set(r["down"] + r["ends"] + r["states"]) <= seen
        row = exported[pid]
        assert row["用户任务"] == r["task"] and row["下滑复核"] == r["coverage"]
        assert row["逐页复核帧（含状态）"].split() == r["observed"]
    assert {r['pic'] for p in m["pages"] for r in p["order"]} <= indexed
    assert {r['pic'] for c in m["channels"] for r in c["rows"]} <= indexed
    for p in m["pages"]:
        if p['order']:
            assert p['children']==list(dict.fromkeys(it['target'] for r in p['order'] for it in r['items'] if 'target' in it))
    def labels(rows):
        return [it['label'] for row in rows for it in row['items']]
    visits = [v for p in pages.values() for v in p["visits"]]
    assert {v['entryId'] for v in brief["batches"][k]["rows"]} <= {v['entryId'] for v in visits+states+m['missing']}
    for v in visits+states:
        assert v["frame"] in indexed and v["stateId"]==frame[v["frame"]]
        if v.get('from'): assert v['events']
        for event in v['events']:
            assert events[event['id']]==(k,event['frames']) and set(event['frames'])<=indexed
    def page(title):
        return next(p for p in m["pages"] if p["title"]==title)
    if k in ("r03","r06"):
        square=m["channels"][2]
        assert square["lead"]["source"]=="用户补充"
        assert "线下活动" not in labels(square["rows"])
        cards=next(r for r in square["rows"] if r["area"]=="热门活动")
        assert cards["pic"]==("E72" if k=="r03" else "E1733")
        assert labels([cards])==["更多","活动卡片","活动日期","报名人数","立即报名"]
        assert not any(t.get("target") for t in cards["items"])
        assert labels(page("我的活动")["order"])[:3]==["报名活动","邀请活动","城市活动"]
    if k=="r03":
        assert {v["entryId"] for v in page("预约试驾")["visits"]}=={"r03-66","r03-145"}
        assert len(page("反馈表单")["visits"])==11
        rec,updates,square=m['channels']
        assert labels(rec['rows'])[:12]==['发布','消息','搜索框','点击查看','立即购车','官方公告','热门活动','智能助手','积分购物','升级尝鲜','置换补贴','车友社群']
        assert labels(updates['rows'])[:4]==['发布','消息','搜索框','最新']
        assert labels(square['rows'])[3:9]==['智界','享界','尊界','尚界','问界','购车攻略']
        assert labels(page("我的订单")["order"])==["精选订单","软件订单","购车订单","服务订单","维保订单","充电订单","占位订单"]
        assert labels(page("服务首页")["order"])[9:15]==["道路救援","车险","预约试驾","体验中心","智选购车","金融试算器"]
        for title in ['预约试驾','购车攻略','智界 V9 专题','文章列表','认证二手车查询']:
            assert sum(a.get("data-pid")==page(title)["id"] for a in attrs)>=2
        assert page("购车攻略")['level']==2
        assert page("我的车辆")['anchor']=="E100"
        for f in ("E167","E283","E573"):
            assert next(p for p in m["pages"] if p["anchor"]==f)['level']==3
    if k=="r06":
        assert not m['channels'][1]['rows'] and m['channels'][1]['gap']
        assert m['channels'][2]['frames']==['E1733','E2018']
        assert not page("预约试驾")['level'] and not page("智选购车")['level']
        assert page("试驾报告正文")["level"]==3 and page("试驾报告正文")["states"][0]["frame"]=="E1559"
        assert page("维保日期选择")["parent"]==page("预约服务")["id"] and not page("维保日期选择")["level"]
    print(k, total, "unique pages,", len(edges), "page pairs,", len(indexed), "gallery frames")

assert covered == set(gallery)
print("264 page reviews, v13 visits, scroll markers, 1036 gallery frames and page CSV match")
catalog=brief['features']
source=json.loads(Path("data/atlas.json").read_text())
assert [len(catalog[k]) for k in ("domains","modules","items")]==[10,31,174]
for k,key in (('domains','domains'),('modules','modules'),('items','functions')):
    for n,raw in zip(catalog[k],source[key]):
        assert n=={field:raw[field] for field in n}
        if k=='items':
            assert set(n)=={'id','parent','industry','evidence','name','status'}
            assert raw['source']=='r06'
assert len({f['id'] for f in catalog['items']})==174
print("10 domains, 31 modules, 174 original function statuses and evidence IDs match")
