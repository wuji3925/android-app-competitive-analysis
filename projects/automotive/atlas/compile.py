"""确定性 HIMA 适配层，输出统一 v1 快照。"""

import re, hashlib, json, sys, collections
from inventory import PKG, rows, write, Path
from framework import STRUCTURE, ALIASES


def tokens(x):
    return re.findall(r"[ET]\d+", x)


def key(s):
    return hashlib.sha256(s.encode()).hexdigest()[:14]


def read(p):
    return json.loads(Path(p).read_text())


def build():
    inventory = read("data/inventory.json")
    visual = {}
    for name in ["historic", "bound", "unbound"]:
        visual.update(read("review/" + name + ".json"))
    app = dict(
        id="HIMA",
        name="鸿蒙智行",
        version="3.0.4.260",
        platform="Android",
        date="2026-12-15",
        source="76678fe735a9bc7fbbf3ef7cf812dce13c54b907",
        batch="HIMA-20261215",
    )
    db = dict(
        schema=1,
        app=app,
        evidence=inventory,
        domains=[],
        modules=[],
        functions=[],
        screens=[],
        states=[],
        entries=[],
        edges=[],
        journeys=[],
        gaps=[],
    )
    ev = {e["id"]: e for e in inventory}
    screens = {}
    states = {}
    pending = []
    for e in inventory:
        i = e["id"]
        oid = e["original"]
        v = (
            visual.get(e["path"])
            or visual.get(e["revision"] + "/" + oid)
            or visual.get(oid)
        )
        if not v:
            pending.append(i)
            continue
        if re.fullmatch("(ETC|ADS|头枕|家充桩)商品详情|(ETC|ADS|头枕)规格", v["page"]):
            v = {
                **v,
                "state": v["page"] + " · " + v["state"],
                "page": "商品规格" if v["page"].endswith("规格") else "商品详情",
            }
        if oid in ("E1553", "E1554", "E1555", "E1556", "E1557", "E1558"):
            v = {
                **v,
                "controls": list(
                    dict.fromkeys(
                        v["controls"]
                        + (
                            ["年度节省说明"]
                            if oid == "E1553"
                            else ["立即解锁隐藏福利", "右上分享"]
                        )
                    )
                ),
            }
        kind = {"服务管理": "半屏", "发布菜单": "浮层", "官网菜单": "侧栏"}.get(
            v["page"], v["kind"]
        )
        sid = "P-" + key("|".join([app["id"], e["version"], v["page"], kind]))
        screen = screens.setdefault(
            sid,
            dict(
                id=sid,
                name=v["page"],
                kind=kind,
                goal=v["goal"],
                tabs=[],
                groups=[],
                evidence=[],
            ),
        )
        for a, b in [("tabs", "tab"), ("groups", "group")]:
            if v[b] not in screen[a]:
                screen[a].append(v[b])
        screen["evidence"].append(i)
        e["screen"] = sid
        e["state"] = "S" + i[1:] if i.startswith("E") else "S-" + i
        st = dict(
            id=e["state"],
            screen=sid,
            evidence=[i],
            role=e["role"],
            **{
                k: v[k]
                for k in ("tab", "group", "state", "controls", "confidence", "review")
            }
        )
        states[i] = st
        for c in dict.fromkeys(v["controls"]):
            db["entries"].append(
                dict(
                    id="C-" + key(i + c),
                    state=st["id"],
                    name=c,
                    evidence=[i],
                    status="可见",
                )
            )
    assert not pending, pending
    db["screens"] = list(screens.values())
    db["states"] = list(states.values())
    main = rows(PKG / "r06/128项逐项核查.csv")
    extra = rows(PKG / "r06/特色入口.csv")
    prior = {r["id"]: r for r in rows(PKG / "r04/industry.csv")}
    extras = collections.defaultdict(list)
    for j, k in ALIASES.items():
        extras[k].append(extra[j - 1])

    def refs(ids):
        return list(dict.fromkeys(ev[x]["screen"] for x in ids))

    for domain, name, goal, chain, mods in STRUCTURE:
        db["domains"].append(dict(id="D-" + domain, name=name, goal=goal, chain=chain))
        for j, (title, indices) in enumerate(mods):
            mid = "M-" + domain + str(j)
            db["modules"].append(dict(id=mid, name=title, parent="D-" + domain))
            for n in indices.split():
                add = n.startswith("X")
                if add:
                    x = extra[int(n[1:]) - 1]
                    fid = "X-" + key(x["模块"] + x["功能"])
                    title2 = x["功能"]
                    goal2 = "识别" + title2 + "入口及可见状态"
                    ids = tokens(x["证据"])
                    status = "入口可见"
                    desc = x["观察及边界"]
                    limit = "只核对所见界面"
                    todo = "按对应条件复查后续状态"
                    other = []
                    alias = []
                else:
                    r = main[int(n) - 1]
                    fid = r["ID"]
                    title2 = r["候选"]
                    goal2 = r["核查目标"]
                    ids = tokens(r["证据"])
                    status = {
                        "实测": "已验证",
                        "部分": "部分验证",
                        "说明": "仅说明",
                        "未见": "未覆盖",
                        "人工": "需本人",
                        "受限": "条件受限",
                    }[r["结果"]]
                    desc = r["入口及观察"]
                    limit = r["限制"]
                    todo = r["前置条件或扩测条件"]
                    alias = extras[int(n)]
                    for x in alias:
                        ids.extend(tokens(x["证据"]))
                    other = tokens(prior[fid]["evidence"])
                ids = list(dict.fromkeys(ids))
                legacy = [
                    i
                    for i, e in ev.items()
                    if e["revision"] == "legacy"
                    and fid in visual[e["path"]].get("items", [])
                ]
                f = dict(
                    id="F-" + fid,
                    name=title2,
                    goal=goal2,
                    parent=mid,
                    desc=desc,
                    condition=limit,
                    follow=todo,
                    role="已登录绑车",
                    vehicle="多车离线",
                    business="见观察及限制",
                    source="r06",
                    version=app["version"],
                    status=status,
                    confidence=(
                        "高"
                        if status == "已验证"
                        else "中" if status in ["部分验证", "入口可见"] else "低"
                    ),
                    review="待人工审核",
                    note="",
                    industry=not add,
                    evidence=ids,
                    related=list(dict.fromkeys(other + legacy)),
                    screens=refs(ids),
                    aliases=[x["功能"] for x in alias],
                )
                if not add:
                    f.update(context=prior[fid]["status"], risk=r["风险"])
                db["functions"].append(f)
                if not add and status != "已验证":
                    db["gaps"].append(
                        dict(
                            id="G-" + fid,
                            target=f["id"],
                            name=title2,
                            reason=limit,
                            task=todo,
                            evidence=ids,
                            status=status,
                        )
                    )
    for rev in ["r06", "r03"]:
        if rev == "r03":
            for r in rows(PKG / rev / "entries.csv"):
                db["entries"].append(
                    dict(
                        **{k: r[k] for k in ("id", "state", "name", "status")},
                        evidence=tokens(r["evidence"])
                    )
                )
                if r["next"]:
                    db["gaps"].append(
                        dict(
                            id="G-" + r["id"],
                            target=r["id"],
                            name=r["name"],
                            reason=r["reason"],
                            task=r["next"],
                            evidence=tokens(r["evidence"]),
                            status=r["status"],
                        )
                    )
        for r in rows(PKG / rev / "routes.csv"):
            a, b = tokens(r["evidence"])
            action = r["action"]
            entry = r.get("entry", "A" + r["id"][1:])
            if rev == "r06":
                db["entries"].append(
                    dict(
                        id=entry,
                        state=ev[a]["state"],
                        name=action,
                        status="有记录",
                        evidence=[a, b],
                    )
                )
            db["edges"].append(
                dict(
                    id=r["id"],
                    entry=entry,
                    source=ev[a]["state"],
                    target=ev[b]["state"],
                    action=action,
                    condition=ev[a]["role"],
                    direction=(
                        "返回"
                        if re.search("返回|退出|回退", action)
                        or (
                            re.match("关闭|取消", action)
                            and ev[a]["screen"] != ev[b]["screen"]
                        )
                        else "页内" if ev[a]["screen"] == ev[b]["screen"] else "前往"
                    ),
                    evidence=[a, b],
                    status="操作记录",
                    revision=rev,
                )
            )
        for r in rows(PKG / rev / "cases.csv"):
            path = tokens(r["path"])
            edge = {a["id"]: a for a in db["edges"]}
            ids = [edge[path[0]]["evidence"][0]] + [
                edge[t]["evidence"][1] for t in path
            ]
            status = "部分验证" if r.get("reason") else "连续记录"
            db["journeys"].append(
                dict(
                    id=r["id"],
                    name=r["name"],
                    start=r["start"],
                    end=r["end"],
                    path=path,
                    evidence=ids,
                    status=status,
                    role=ev[ids[0]]["role"],
                    limit=r.get("reason") or "只验证到最后一帧所见状态",
                )
            )
            if r.get("reason"):
                db["gaps"].append(
                    dict(
                        id="G-" + r["id"],
                        target=r["id"],
                        name=r["name"],
                        reason=r["reason"],
                        task=r["next"],
                        status=status,
                        evidence=ids,
                    )
                )
    for name, ids, limit in [
        ("绑定与认证", "E1426 E1430", "缺首次绑定前态，需独立未认证样本。"),
        ("远程控车", "E1365 E1477 E1464", "离线，仅见控件。需安全演示环境及本人授权。"),
        (
            "选配与价格联动",
            "E1970 E1988 E1991 E1997 E2008",
            "多张配置快照，仍需连续步骤。",
        ),
    ]:
        db["journeys"].append(
            dict(
                id="J-" + key(name),
                name=name,
                path=[],
                evidence=ids.split(),
                status="待验证",
                role="已绑车 · 离线",
                limit=limit,
            )
        )
    for s in states.values():
        s["domains"] = list(
            dict.fromkeys(
                next(m["parent"] for m in db["modules"] if m["id"] == f["parent"])
                for f in db["functions"]
                if s["evidence"][0] in f["evidence"] + f["related"]
            )
        )
    from enrich import classify

    classify(db)
    print({k: len(v) for k, v in db.items() if isinstance(v, list)})
    write("data/atlas.json", db)


if __name__ == "__main__":
    build()
