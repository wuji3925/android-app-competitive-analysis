"""Verify r07 as restricted variants. No images leave the source directory."""

from inventory import PKG, rows, Path, ROOT, hashlib, json
from PIL import Image
import sys


def verify(project):
    base = project / PKG.relative_to(ROOT) / "r07"
    manifest = rows(base / "manifest.csv")
    ids = {
        e["id"]
        for e in json.loads(Path("data/inventory.json").read_text())
        if e["id"].startswith("E") and "-" not in e["id"]
    }
    assert len(ids) == len(manifest) and {e["id"] for e in manifest} == ids
    assert {x["file"] for x in manifest} == {
        str(p.relative_to(base)) for p in (base / "screens").glob("*.png")
    }
    for x in manifest:
        p = base / x["file"]
        assert x["file"] == "screens/" + x["id"] + ".png"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == x["sha256"], x["id"]
        with Image.open(p) as im:
            assert im.size == (1176, 2480)
            im.verify()
    print(
        len(ids),
        "r07 private variants verified",
        sum(bool(x["notification_xyxy"]) for x in manifest),
        "notification masks",
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT)
