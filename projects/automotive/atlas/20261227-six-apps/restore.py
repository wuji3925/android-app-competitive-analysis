"""还原 2026-12-27 汽车 App 实测。Python 3.9+ 标准库。默认只读取本地文件。"""
import argparse
import hashlib
import shutil
import tempfile
import http.client
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

BASE = Path(__file__).resolve().parent
URL = ("https://raw.githubusercontent.com/wuji3925/android-app-competitive-analysis/"
       "main/projects/automotive/atlas/20261227-six-apps/")
MANIFEST = "e905d269145241f0ae4ce1a9459e055ca60856230f5ff78296c0ae778036b1c4"
PARTS = """
d63bb8296aeaf72845a38966076a2bf03ec78cbfef68cdbeb91c2df8b505f603
013be1449d6e99c7b561dc3849a81a98b08ceee5bc1e2f041dac8e0ab3d11dae
ccb9390df150c07ffc3b7828040ea21f397e8168e15e479fe8c78f23693f3394
d62f8a119432e844de6be3bbcab337eb42b98ab817155067e178821f9f1b8186
ac3bea989655ff9303e8edafb887b4185bdcba6aac5809bd0c3b9e1bd2021058
a84e75b3415c70132f17d301fa164e155a1086efee2193280e6a36024f2de820
d64f017744c722e49453c3091175d5e92f93d5aa2569ebbbace6ac4b90a0de61
933496871c2e491033f43516935b4d0b17e2bd02f114172023ee134fb75ea064
170b5363efe02913f8b754378db2724f4e7e024b50b0798bccd55f0514948c01
a42c437263f9c7dcdfa27f732af2700f4446127cc45fa8412c7acff84eef2a6f
846a1e61c8373c91eeec4be633ff441143b83de8de79ee4d6ec808bfd5c1e2a9
c31d54ffd843a382cd0dc79f3f08dab5123d591c9120aff98202e91c467af296
6c72cd7e494d40456ad9600eaf3e15f313237bd05a9b5916d839b4eb6dd1803e
aa8937ecfcfa8b7d9fabd4cbec5e053045b76792534f1e9f429ba3050ce78bda
e2de58d4d20f4bf1ca84c7f607998c8f96b550de6818ea3b76e6324c91c65403
94356ea9df2b380f59554350676fc138ea4f45168aa376cfb1c04d07d43a8c35
6405605c9bab0f6884ec70fd88f8728ed90f089db1595f8cf33d74b1c7ce7a25
8247ac2aca421cd315097bf1ecd4c7982a7547a5fc6fcac7ea13b812c7fa6e93
81b653040379ee6156dc9068a3006562394ea17eb503275978ee8e4e534d95a8
a70e5dc6b4e51503ed2623d9a8d238cc22020b361bdb6d52fa39cf98f240e942
4f20b185219edcb3e8b23152c04365d196411e25d4b11f19fb60dc561d32c43e
d0d6e2df2c4bff757a93a1e3b017e7329711f54390c2251f418d36e25735cc09
1f9afcc452fe70f7d09e537bdea04bc9343aa074d487dcffbd039338c3a4b292
659f04d0674dec620913fe13d7eafcdd4239f07a83672a74edf0ac5e12bf6014
b7c4dc877d265d87a2f985cacb5bd66b43625040995bc84a56d7c20315c771c6
8a4c72bca4eb2294865174706a38019a0590ee41937d8ce9fadbbe6fe41bfe4d
4ac5af11f2d9715f174e0e34d307ae446f52d5b559b8b0e053dfd4529c0da603
65e2ac805f7bdb679318b982a3d7e06367861e62cf2facda3a79c450627b2bd6
9b808848d827c7a33ed9f1ee6292de7db81005bfebe48cb63d63fa9ca35e5cd9
0a36d7f678ac0facdb52267022bffaf74180d21601b42b07f7ae258efca26b5d
533fbec82da02c914dc5fd3fe23d50d15f459f4d4bf81af28418425f1fb896eb
c67f98cedccea082aa9cb654d966a31c093b051aad94a6d1a60a522555599f15
824013ca88f1bea95fead87ceb1b237ecc44b657c2260939299f4c17fb2b498c
2d1d4a2be175183953f42d9d846b854f05f74d925c77cfd4ede566085094bc09
9d80d83a58abd9e8ace6857eda42f1d47336059bc7d547ac78a1f42f64743510
6945cb1157e1e149fd416ec3c75fa34b105fc9d5740a62adfaffeab329063bb4
42067f51a3ba4ef6aeab76ef82b61663e03d6afcb3dbb98bd37e1eb98ce4398f
551fbf2c4d3f92481643c83a27e03462da69beaf89232d9d2ba893e7544a1ca2
3bd75568aa62d088e1b09b19d62d3580457cbbc8369b5ad54c71bfa55d40ce02
57bef06d934196eb7cd0e125cf2b0cd76593e9390f5135ff733a4e44156cc665
acd1a296dea9e9f47b6da679d4305a95688a8527ee7912552465e349715648f9
d24f6ad7e161726260dae1593eabfbba747a89ca0c0b251267377047b5380115
63b9e6b45998c0e2f150cfb0b34d3a2d6a99c3a5f25db7849791553697511755
f89020867937058e52f9c4bf22abc160001ca64abf59717331b862cab9181937
c7364137117a44b8d01c3cbd143767f54be28e2905a2f41511e38cc53e26c757
c5f9a0e108ae9d4b2bd64b39ba1813981035696f1bede5367189db2fc5f55bac
6248595711054e91d0b2857bf778aaaf777a110755c088b5cc06e640eb3b4ebf
f4484e181f9cbee95152a10c45cf42d71328ff2861f58cc4c63c3dcc4adec28b
49afc86ca6b9f9630904654083958b0a0b855cdddb0db4fb3df5fea9cc591bda
aa367c07c4f534a6087d861ce7654fa03c6fef41868b5955b32e996c4720279a
3e0fe494ce2a3cc2c5ba013d8a488404781752b10b324473a4d8330b6383ad5a
54930c5a94eeebed508cb247fccb3b4f5845c22fc59d44de3e15c5a75f69eff2
1b6b05bab9e3338dbfa8aa860a6de2b06640fbfcd69373db6dd86080ff85eca2
ac83ff532d553430b346ca18b042c1f3cb7c760522a95dcc0611a6f07a66b42d
""".strip().splitlines()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for data in iter(lambda: src.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()


def get_part(number, expected, download):
    name = f"parts/{number:02}/site/atlas-safe.zip"
    path = BASE / name
    if path.exists():
        if digest(path) != expected:
            raise ValueError(f"分包校验失败，请另存原文件后重新下载 {name}")
        return path
    if not download:
        raise ValueError(f"缺少 {name}，可加 --download 下载缺少的分包")
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"下载 {number}/{len(PARTS)}", flush=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        file = Path(tmp) / "download"
        for attempt in range(6):
            try:
                with urllib.request.urlopen(URL + name, timeout=120) as response:
                    with file.open("wb") as dest:
                        shutil.copyfileobj(response, dest)
                if digest(file) != expected:
                    raise ValueError(f"下载内容不符 {name}")
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError,
                    http.client.IncompleteRead, ValueError) as exc:
                if isinstance(exc, urllib.error.HTTPError) and exc.code not in (
                        408, 429, 500, 502, 503, 504):
                    raise
                if attempt == 5:
                    raise OSError(f"请稍后用相同命令续传 {name}，{exc}") from exc
                delay = 2 ** attempt
                print(f"分包 {number} 暂时无法下载，{delay} 秒后重试", flush=True)
                time.sleep(delay)
        if path.exists():
            raise FileExistsError(str(path))
        file.rename(path)
    return path


def restore(root, download):
    if root.exists():
        raise ValueError("目标目录已存在，请指定一个新目录")
    root.parent.mkdir(parents=True, exist_ok=True)
    parts = [get_part(i, h, download) for i, h in enumerate(PARTS, 1)]
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        out = Path(tmp) / "study"
        out.mkdir()
        files = set()
        for path in parts:
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    rel = PurePosixPath(name)
                    if (not name or name != rel.as_posix() or rel.is_absolute()
                            or ".." in rel.parts or "\\" in name or ":" in name or name in files):
                        raise ValueError("无效路径 " + name)
                    dest = out / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(name) as src, dest.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
                    files.add(name)
        deck = "汇报材料.zip"
        with (out / deck).open("xb") as dst:
            for suffix in [".001", ".002"]:
                name = deck + suffix
                with (out / name).open("rb") as src:
                    shutil.copyfileobj(src, dst)
                (out / name).unlink()
                files.remove(name)
        files.add(deck)
        manifest = out / "SHA256SUMS"
        if digest(manifest) != MANIFEST:
            raise ValueError("原始清单不符")
        files.remove(manifest.name)
        if len(files) != 3054:
            raise ValueError("文件数量不符")
        for line in manifest.read_text(encoding="utf-8").splitlines():
            h, name = line.split("  ", 1)
            if name not in files or digest(out / name) != h:
                raise ValueError("文件校验失败 " + name)
            files.remove(name)
        if files:
            raise ValueError("存在清单外文件")
        if root.exists():
            raise FileExistsError(str(root))
        out.rename(root)
    print("3,054 个文件及原始清单全部通过校验。请打开", root / "index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, nargs="?", default=BASE / "成果", help="新的输出目录")
    parser.add_argument("--download", action="store_true", help="从 GitHub 下载缺少的分包，最多约 2.02 GB")
    args = parser.parse_args()
    try:
        restore(args.target.absolute(), args.download)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"还原失败，{exc}\n")
