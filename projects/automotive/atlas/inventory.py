"""只读盘点。缓存按内容摘要命名，单图处理成功才移动文件。"""

import hashlib, json, csv, re, sys
from pathlib import Path
from PIL import Image
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "竞品知识库/鸿蒙智行"
PKG = BASE / "versions/3.0.4.260/packages/HIMA-20261215"


def rows(f):
    with open(f, encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def write(file, obj):
    p = Path(file)
    tmp = p.with_suffix(".part")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1))
    tmp.replace(p)


def inventory():
    dst = Path(".private/thumbs")
    dst.mkdir(exist_ok=True, parents=True)
    files = {}
    ids = {}
    evidence = {}

    def register(p, r, rev):
        name = str(p.relative_to(ROOT))
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        assert sha == r["sha256"], name
        legacy = rev == "legacy"
        eid = r.get("id") or r["evidence_id"]
        uid = ids.setdefault(
            (eid, sha), eid if eid not in evidence else eid + "-" + rev
        )
        img = dst / (sha[:20] + ".webp")
        if not img.exists():
            with Image.open(p) as im:
                im.load()
                im.thumbnail((320, 710))
                im.convert("RGB").save(img.with_suffix(".tmp"), "WEBP", quality=77)
                img.with_suffix(".tmp").replace(img)
        files[name] = uid
        x = evidence.setdefault(
            uid,
            dict(
                id=uid,
                path=name,
                sha=sha,
                revision=rev,
                original=eid,
                aliases=[],
                role=(
                    "未知"
                    if legacy
                    else "已登录未绑车" if rev < "r05" else "已绑车 · 离线"
                ),
                platform="未知" if legacy else "Android",
                version="未知" if legacy else "3.0.4.260",
            ),
        )
        x["aliases"].append(name)

    for d in sorted(PKG.glob("r[0-9][0-9]"), reverse=True):
        if d.name == "r07":
            continue  # private variants are handled by originals.py
        for r in rows(d / "evidence.csv"):
            register(d / r["file"], r, d.name)
    for m in BASE.glob("evidence/*import/manifest.csv"):
        for r in rows(m):
            register(m.parent / r["relative_path"], r, "legacy")
    actual = {
        str(p.relative_to(ROOT))
        for p in BASE.rglob("*")
        if "r07" not in p.parts
        and p.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg")
    }
    assert actual == set(files), actual ^ set(files)
    seen = {}
    for e in evidence.values():
        e["sameAs"] = seen.setdefault(e["sha"], e["id"])
    print(len(files), "files", len(evidence), "records", len(seen), "unique")
    write("data/inventory.json", list(evidence.values()))


if __name__ == "__main__":
    inventory()
