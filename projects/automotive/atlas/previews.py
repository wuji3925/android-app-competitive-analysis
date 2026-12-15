"""Build owner-only previews from the reviewed r07 manifest. Never fall back to other batches."""
from inventory import ROOT, PKG, rows, Path, Image, write, hashlib
from originals import verify
from concurrent.futures import ThreadPoolExecutor

cache = Path(".private/r07-540")
base = PKG / "r07"

def convert(row):
    source = base / row["file"]
    digest = row["sha256"]
    dest = cache / (digest + ".webp")
    if not dest.exists():
        with Image.open(source) as im:
            im.thumbnail((540, 1140))
            im.convert("RGB").save(dest.with_suffix(".part"), "WEBP", quality=83)
            dest.with_suffix(".part").replace(dest)
    return row["id"], dict(path=str(source.relative_to(ROOT)), sha=digest,
                            preview=hashlib.sha256(dest.read_bytes()).hexdigest(),
                            notification=bool(row["notification_xyxy"]))

if __name__ == "__main__":
    verify(ROOT)
    cache.mkdir(parents=True, exist_ok=True)
    manifest = rows(base / "manifest.csv")
    unique = {x["sha256"]: x for x in manifest}
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(convert, unique.values()))
    write(cache/"index.json", dict(map(convert, manifest)))
