import json, collections, hashlib, csv, sys, xml.etree.ElementTree as ET
from pathlib import Path
import jsonschema
from inventory import ROOT, write


def validate(d, archive=False):
    schema = json.loads(Path(__file__).with_name("atlas.schema.json").read_text())
    jsonschema.Draft202012Validator(schema).validate(d)
    used = set()
    for k, a in d.items():
        if isinstance(a, list):
            for x in a:
                assert x["id"] not in used, (k, x["id"])
                used.add(x["id"])

    def idx(k):
        return {x["id"]: x for x in d[k]}

    ev, st, ed, ps, en, ms, ds = [
        idx(k)
        for k in (
            "evidence",
            "states",
            "edges",
            "screens",
            "entries",
            "modules",
            "domains",
        )
    ]
    for k in ("functions", "states", "entries", "edges", "journeys", "screens", "gaps"):
        for x in d[k]:
            assert set(x["evidence"]) <= set(ev), x["id"]
    for x in ev.values():
        assert (
            st[x["state"]]["screen"] == x["screen"]
            and x["id"] in ps[x["screen"]]["evidence"]
        )
        if archive:
            for file in x["aliases"]:
                assert (
                    hashlib.sha256((ROOT / file).read_bytes()).hexdigest() == x["sha"]
                ), file
    for x in st.values():
        assert (
            x["screen"] in ps
            and set(x["domains"]) <= ds.keys()
            and x["inferredDomain"] in ds
        )
        assert x["state"] != "待复核"
    for x in ps.values():
        assert x["evidence"] and all(ev[i]["screen"] == x["id"] for i in x["evidence"])
    for x in en.values():
        assert x["state"] in st, x
    for x in ed.values():
        assert [st[x[k]]["evidence"][0] for k in ("source", "target")] == x["evidence"]
        if "entry" in x:
            assert en[x["entry"]]["state"] == x["source"], x
    for j in d["journeys"]:
        if not j["path"]:
            assert j["status"] == "待验证"
            continue
        a = j["start"]
        for i, k in enumerate(j["path"]):
            r = ed[k]
            assert r["source"] == a and j["evidence"][i : i + 2] == r["evidence"], j[
                "id"
            ]
            a = r["target"]
        assert a == j["end"]
    for m in ms.values():
        assert m["parent"] in ds
    for f in d["functions"]:
        assert f["parent"] in ms and set(f["related"]) <= ev.keys()
        assert set(f["screens"]) == {ev[i]["screen"] for i in f["evidence"]}
        if f["status"] == "已验证":
            assert f["evidence"] and all(
                ev[i]["platform"] == d["app"]["platform"]
                and ev[i]["version"] == f["version"]
                for i in f["evidence"]
            )
    for g in d["gaps"]:
        assert g["target"] in used and g["task"], g
    if archive:
        assert all(
            (
                e["platform"] == "未知"
                if e["revision"] == "legacy"
                else e["platform"] == "Android"
            )
            for e in ev.values()
        )
    print("通过", len(used), "IDs", len(ev), "证据", len(ps), "页面", len(ed), "事件")


if __name__ == "__main__":
    data = json.loads(
        Path(sys.argv[1] if len(sys.argv) > 1 else "data/atlas.json").read_text()
    )
    d = data.get("data", data)
    validate(d, len(sys.argv) == 1)
    if len(sys.argv) == 1 and Path("output/信息架构.drawio").exists():
        tree = ET.parse("output/信息架构.drawio")
        ids = [x.get("id") for x in tree.findall(".//mxCell")]
        assert len(ids) == len(set(ids))
        for x in tree.findall(".//mxCell[@edge]"):
            assert x.get("source") in ids and x.get("target") in ids
        names = [x.get("value") for x in tree.findall(".//mxCell")]
        svg = ET.parse("output/全景信息架构.svg")
        texts = [t.text for t in svg.iter()]
        assert all(f["name"] in names and f["name"] in texts for f in d["functions"])
        for k, file in [
            ("functions", "功能清单"),
            ("gaps", "补测任务"),
            ("evidence", "原始证据索引"),
        ]:
            with open("output/" + file + ".csv", encoding="utf-8-sig") as stream:
                assert len(list(csv.DictReader(stream))) == len(d[k])
        print("SVG Draw.io CSV 校验通过")
