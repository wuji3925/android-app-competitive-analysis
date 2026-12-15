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
