import unittest, json, tempfile, copy, hashlib
from pathlib import Path
from reconcile import reconcile, scan
from audit import validate


class Merge(unittest.TestCase):
    def setUp(self):
        self.base = {
            "app": {"id": "TEST", "version": "1", "platform": "Android"},
            "screens": [{"id": "P", "name": "A", "goal": "baseline"}],
        }
        self.save = {
            "data": copy.deepcopy(self.base),
            "layout": {"P": {"x": 101}},
            "log": ["note"],
        }
        self.new = copy.deepcopy(self.base)

    def test_three_way(self):
        self.save["data"]["screens"][0]["name"] = "修改"
        self.new["screens"][0].update(name="上游", goal="改版")
        self.new["screens"].append({"id": "Q"})
        result = reconcile(self.base, self.save, self.new)
        self.assertEqual(
            result["data"]["screens"][0], dict(id="P", name="修改", goal="改版")
        )
        self.assertEqual(result["reconciliation"]["added"], ["screens/Q"])
        self.assertEqual(result["reconciliation"]["conflicts"][0]["field"], "name")
        self.assertEqual(result["layout"], self.save["layout"])

    def test_missing(self):
        self.new["screens"] = []
        result = reconcile(self.base, self.save, self.new)
        self.assertEqual(result["data"], self.base)
        self.assertTrue(result["reconciliation"]["missing"])

    def test_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, blob in [
                ("same", b"1"),
                ("copy", b"1"),
                ("change", b"2"),
                ("new", b"3"),
            ]:
                Path(tmp, name + ".png").write_bytes(blob)
            old = dict(
                evidence=[
                    dict(
                        aliases=["same.png", "change.png"],
                        id="E1",
                        sha=hashlib.sha256(b"1").hexdigest(),
                        screen="P",
                    )
                ],
                functions=[],
            )
            diff = scan(tmp, old)
            self.assertCountEqual(
                [e["change"] for e in diff], ["重复", "内容变化", "新增待辨识"]
            )

    def test_version(self):
        self.new["app"]["version"] = "2"
        with self.assertRaises(ValueError):
            reconcile(self.base, self.save, self.new)

    def test_actual(self):
        d = json.loads(Path("data/atlas.json").read_text())
        self.assertEqual(len({e["sha"] for e in d["evidence"]}), 753)
        self.assertEqual(sum(len(e["aliases"]) for e in d["evidence"]), 1821)
        self.assertEqual(sum(f["status"] == "已验证" for f in d["functions"]), 66)
        self.assertEqual(len({s["name"] for s in d["functions"]}), 174)
        for i in ("T51", "T204", "T350"):
            self.assertEqual(
                next(e["direction"] for e in d["edges"] if e["id"] == i), "返回"
            )
        self.assertEqual(len({(e["sha"], e["screen"]) for e in d["evidence"]}), 753)
        n = copy.deepcopy(d)
        n["edges"][0]["target"] = "BAD"
        with self.assertRaises((KeyError, AssertionError)):
            validate(n)

    def test_share(self):
        raw = (
            Path("output/可转发·去敏工作台.html")
            .read_text()
            .split('id="data">')[1]
            .split("</script>")[0]
        )
        x = json.loads(raw)
        self.assertFalse(x["media"])
        self.assertNotRegex(
            raw, r"竞品知识库|/Users/|@|微信图片|github.com|[0-9a-f]{64}"
        )
        self.assertEqual(len(x["data"]["evidence"]), 1036)
        self.assertFalse(any("path" in a or "sha" in a for a in x["data"]["evidence"]))


if __name__ == "__main__":
    unittest.main()


class Supplement(unittest.TestCase):
    def test_one_frame_only(self):
        from supplement import add

        d = json.loads(Path("data/atlas.json").read_text())
        e = d["evidence"][0]
        f = d["functions"][0]
        item = dict(
            id="test-new",
            path=e["path"],
            screen=e["screen"],
            role=e["role"],
            revision="example",
            domain="D-car",
            tab="爱车",
            group="车辆概览",
            controls=["新控件"],
            state="重复帧回归",
            confidence="低",
            review="演练",
            related=[f["id"]],
            feature=dict(
                id="F-sample", parent=f["parent"], name="临时样本", goal="仅供测试"
            ),
        )
        with tempfile.TemporaryDirectory() as tmp:
            import os

            here = os.getcwd()
            try:
                os.chdir(tmp)
                result = add(d, [item])
                self.assertEqual(add(d, [item]), [])
                self.assertIn("重复画面", result[0]["changes"])
                self.assertIn("新入口", result[0]["changes"])
                self.assertIn("新功能待核", result[0]["changes"])
                validate(d)
            finally:
                os.chdir(here)
