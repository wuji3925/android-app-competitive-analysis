"""Three-way reconcile. python reconcile.py baseline.json snapshot.json incoming.json result.json"""

import sys, json, hashlib
from pathlib import Path
from inventory import write


def ix(data):
    return {i["id"]: i for i in data}


def reconcile(before, save, incoming):
    current = save.get("data", save)
    if len({d["app"]["id"] for d in (before, current, incoming)}) != 1:
        raise ValueError("禁止跨 App 自动合并")
    if any(
        d["app"]["version"] != before["app"]["version"]
        or d["app"]["platform"] != before["app"]["platform"]
        for d in (current, incoming)
    ):
        raise ValueError("跨版本或跨端请单独建档")
    report = {
        s: []
        for s in ["added", "changed", "missing", "conflicts", "manual", "duplicates"]
    }
    result = {**current}
    for k, items in before.items():
        if not isinstance(items, list):
            continue
        old = ix(items)
        hand = ix(current[k])
        new = ix(incoming[k])
        output = []
        hashes = {s["sha"]: s["id"] for s in items if s.get("sha")}
        for ident in dict.fromkeys([*old, *hand, *new]):
            base = old.get(ident)
            local = hand.get(ident)
            auto = new.get(ident)
            ref = k + "/" + ident
            if base != local:
                report["manual"].append(ref)
            if auto != base:
                report[
                    "added" if not base else "missing" if not auto else "changed"
                ].append(ref)
            if auto and not base and auto.get("sha") in hashes:
                report["duplicates"].append([ref, hashes[auto["sha"]]])
            if base and not auto:
                report["conflicts"].append(
                    dict(
                        id=ref,
                        field="上游缺失，保留现场",
                        previous=base,
                        local=local,
                        incoming=None,
                    )
                )
                chosen = local
            elif local == base:
                chosen = auto
            elif auto == base or local == auto:
                chosen = local
            elif not local or not auto or not base:
                chosen = local
                report["conflicts"].append(
                    dict(
                        id=ref, field="实体", previous=base, local=local, incoming=auto
                    )
                )
            else:
                chosen = dict(local)
                for field in set(base) | set(local) | set(auto):
                    if auto.get(field) == base.get(field) or local.get(
                        field
                    ) == auto.get(field):
                        continue
                    if local.get(field) == base.get(field) and not (
                        local.get("review") == "人工修订"
                        and field
                        in (
                            "evidence",
                            "status",
                            "name",
                            "parent",
                            "desc",
                            "goal",
                            "screens",
                        )
                    ):
                        if field in auto:
                            chosen[field] = auto[field]
                        else:
                            chosen.pop(field, None)
                    else:
                        report["conflicts"].append(
                            dict(
                                id=ref,
                                field=field,
                                previous=base.get(field),
                                local=local.get(field),
                                incoming=auto.get(field),
                            )
                        )
            if chosen:
                output.append(chosen)
        result[k] = output
    return dict(
        data=result,
        layout=save.get("layout", {}),
        log=save.get("log", []),
        reconciliation=report,
    )


def scan(root, old):
    # 补图目录须沿用相对路径。只输出待核分类，不依据图号新建业务结论。
    known = {name: e for e in old["evidence"] for name in e["aliases"]}
    byhash = {e["sha"]: e for e in old["evidence"]}
    r = []
    for path in Path(root).rglob("*"):
        if path.suffix.lower() not in (".webp", ".png", ".jpeg", ".jpg"):
            continue
        name = str(path.relative_to(root))
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        prev = known.get(name)
        eq = byhash.get(sha)
        if prev and prev["sha"] == sha:
            continue
        r.append(
            dict(
                path=name,
                sha=sha,
                change="重复" if eq else "内容变化" if prev else "新增待辨识",
                match=(eq or prev or {}).get("screen"),
                linked=[
                    x["id"]
                    for x in old["functions"]
                    if (eq or prev or {}).get("id") in x["evidence"] + x["related"]
                ],
                review="对照页面职责、入口与状态。复核后分类至 screens、entries、states 或 functions。",
            )
        )
    return r


if __name__ == "__main__":

    def read(p):
        return json.loads(Path(p).read_text())

    if sys.argv[1] == "scan":
        _, _, root, old, out = sys.argv
        data = scan(root, read(old))
    else:
        _, base, hand, new, out = sys.argv
        data = reconcile(read(base), read(hand), read(new))
    if Path(out).exists():
        raise SystemExit("另选新路径保存")
    write(out, data)
