"""Add reviewed image records to a baseline without reprocessing existing images."""

import hashlib, json, sys
from pathlib import Path
from PIL import Image
from inventory import ROOT, write
from audit import validate


def add(d, items, root=ROOT):
    log = []
    for x in items:
        p = (root / x["path"]).resolve()
        p.relative_to(root.resolve())
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        eid = x["id"]
        sid = x["screen"]
        state = "SS-" + eid
        seen = next((e for e in d["evidence"] if e["id"] == eid), None)
        if seen:
            if seen["sha"] != sha:
                raise ValueError("内容变化须另建修订图号 " + eid)
            continue
        match = next((e for e in d["evidence"] if e["sha"] == sha), None)
        thumb = Path(".private/thumbs") / (sha[:20] + ".webp")
        thumb.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(p) as img:
            img.thumbnail((320, 710))
            img.convert("RGB").save(thumb, "WEBP", quality=77)
        event = dict(
            id=eid,
            screen=sid,
            state=state,
            role=x["role"],
            platform=d["app"]["platform"],
            version=d["app"]["version"],
            sha=sha,
            path=x["path"],
            aliases=[x["path"]],
            revision=x["revision"],
            original=eid,
            sameAs=match["id"] if match else eid,
        )
        d["evidence"].append(event)
        changes = ["重复画面" if match else "新状态"]
        screen = next((s for s in d["screens"] if s["id"] == sid), None)
        if screen is None:
            changes.append("新页面")
            screen = dict(
                id=sid,
                name=x["page"],
                kind=x["kind"],
                goal=x["goal"],
                tabs=[],
                groups=[],
                evidence=[],
            )
            d["screens"].append(screen)
        for k, col in [("tab", "tabs"), ("group", "groups")]:
            if x[k] not in screen[col]:
                screen[col].append(x[k])
        known = {c for st in d["states"] if st["screen"] == sid for c in st["controls"]}
        if set(x["controls"]) - known:
            changes.append("新入口")
        screen["evidence"].append(eid)
        d["states"].append(
            dict(
                id=state,
                evidence=[eid],
                domains=[],
                attribution="补录待核",
                businessState=x.get("business", "待核"),
                vehicle=x.get("vehicle", "待核"),
                inferredDomain=x["domain"],
                **{
                    k: x[k]
                    for k in [
                        "state",
                        "screen",
                        "role",
                        "tab",
                        "group",
                        "review",
                        "controls",
                        "confidence",
                    ]
                }
            )
        )
        for ctrl in x["controls"]:
            d["entries"].append(
                dict(
                    id="C-" + hashlib.sha256((eid + ctrl).encode()).hexdigest()[:14],
                    state=state,
                    evidence=[eid],
                    name=ctrl,
                    status="可见",
                )
            )
        if x.get("feature"):
            changes.append("新功能待核")
            f = x["feature"]
            d["functions"].append(
                dict(
                    id=f["id"],
                    parent=f["parent"],
                    name=f["name"],
                    goal=f["goal"],
                    desc=x["state"],
                    source=x["revision"],
                    role=x["role"],
                    vehicle=x.get("vehicle", "待核"),
                    business=x.get("business", "待核"),
                    version=d["app"]["version"],
                    condition="仅见补图",
                    follow="复核入口和目标",
                    review="待核",
                    note="",
                    industry=False,
                    confidence=x["confidence"],
                    status="待验证",
                    evidence=[eid],
                    related=[],
                    screens=[sid],
                    aliases=[],
                )
            )
            d["gaps"].append(
                dict(
                    id="G-" + eid,
                    target=f["id"],
                    name=f["name"],
                    reason="仅见补图",
                    task="复核入口和目标",
                    evidence=[eid],
                    status="待验证",
                )
            )
        for fid in x.get("related", []):
            f = next(f for f in d["functions"] if f["id"] == fid)
            f["related"].append(eid)
        log.append(dict(id=eid, changes=changes))
    return log


if __name__ == "__main__":
    _, base, patch, out = sys.argv
    if Path(out).exists():
        raise ValueError("请用新文件名")
    data = json.loads(Path(base).read_text())
    log = add(data, json.loads(Path(patch).read_text()))
    validate(data)
    write(out, data)
    write(out + ".changes.json", log)
