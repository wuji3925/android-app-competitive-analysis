import { chromium } from "playwright";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
import { mindTree, branchLayout, spreadLayout } from "../src/mind.js";
import { routeModel } from "../src/routes.js";
const path = "output/可转发·去敏工作台.html";
const { routes } = JSON.parse(
  readFileSync(path, "utf8").split('id="data">')[1].split("</script>")[0],
);
const browser = await chromium.launch();
try {
  const p = await browser.newPage({
    viewport: { width: 1440, height: 880 },
    offline: true,
  });
  p.setDefaultTimeout(4500);
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  for (const [batch, scope] of Object.entries(routes)) {
    const m = routeModel(scope),
      { nodes, edges } = branchLayout(mindTree(m, { complete: true }));
    function checkTree({ nodes, edges }, expected) {
      assert.deepEqual(
        nodes
          .filter((n) => n.entry)
          .map((n) => n.id)
          .sort(),
        expected.map((n) => n.entryId).sort(),
      );
      assert.equal(new Set(nodes.map((n) => n.id)).size, nodes.length);
      assert.equal(edges.length, nodes.length - 1);
      for (const t of nodes)
        for (const v of nodes) {
          if (t === v) continue;
          assert(
            t.position.x + t.width <= v.position.x ||
              v.position.x + v.width <= t.position.x ||
              t.position.y + t.height <= v.position.y ||
              v.position.y + v.height <= t.position.y,
            "overlap " + t.id + " " + v.id,
          );
        }
    }
    checkTree({ nodes, edges }, m.all);
    checkTree(spreadLayout(mindTree(m, { complete: true })), m.all);
    for (const tab of m.roots) {
      const tree = mindTree({
        ...m,
        tab: tab.slot,
        current: tab,
        trailList: [tab],
      });
      checkTree(
        spreadLayout(tree),
        m.all.filter((t) => t.slot === tab.slot),
      );
    }
    await p.goto(pathToFileURL("output/页面导图-" + batch + ".svg").href);
    const svg = await p.evaluate(() => ({
      count: document.querySelectorAll("g>rect").length,
      overflow: [...document.querySelectorAll("g>text")]
        .filter(
          (t) =>
            t.getBBox().width >
            t.parentNode.querySelector("rect").width.baseVal.value - 20,
        )
        .map((t) => t.textContent),
    }));
    assert.equal(svg.count, nodes.length);
    assert.deepEqual(svg.overflow, []);
    console.log(
      batch,
      "complete mind map",
      nodes.length,
      "nodes",
      edges.length,
      "edges, no overlap",
    );
  }
  await p.goto(pathToFileURL(path).href);
  const btn = (t) =>
    p.locator('.pageMap .tools button[title="' + t + '"]').click();
  const goto = (id) => p.locator('[data-node="' + id + '"]').click();
  const wait = () => p.waitForTimeout(320);
  await wait();
  const pos = () =>
    p
      .locator(".mindTile.tab")
      .evaluateAll((ns) =>
        ns.map((el) => [
          el.getBoundingClientRect().x,
          el.getBoundingClientRect().y,
        ]),
      );
  let a = await pos();
  assert(
    a.length === 5 &&
      a.every(([x, y], i) => !i || (x > a[i - 1][0] && y === a[0][1])),
  );
  await btn("切换横纵布局");
  await wait();
  a = await pos();
  assert(a.every(([x, y], i) => !i || (x === a[0][0] && y > a[i - 1][1])));
  await btn("切换横纵布局");
  await wait();
  await btn("全屏");
  await wait();
  const size = await p.locator(".pageMap").boundingBox();
  console.log("fullscreen", size);
  assert.equal(size.width, 1440);
  await btn("全屏");
  await wait();
  const zoom = () => p.locator(".pageMap .tools span").innerText();
  const before = parseInt(await zoom());
  await btn("放大");
  await wait();
  assert(parseInt(await zoom()) > before);
  await btn("适应画布");
  await wait();
  const model = routeModel(routes.r06);
  const fitCheck = async (expected) => {
    const { ids, outside } = await p.locator(".pageMap").evaluate((map) => {
      const b = map.getBoundingClientRect(),
        nodes = [...map.querySelectorAll(".mindTile")];
      return {
        ids: nodes.map((n) => n.dataset.node).filter(Boolean),
        outside: nodes
          .filter((n) => {
            const a = n.getBoundingClientRect();
            return (
              a.left < b.left - 1 ||
              a.top < b.top - 1 ||
              a.right > b.right + 1 ||
              a.bottom > b.bottom + 1
            );
          })
          .map((n) => n.dataset.node),
      };
    });
    assert.deepEqual(
      ids.filter((x) => x.startsWith("r06-")).sort(),
      expected.map((n) => n.entryId).sort(),
    );
    assert.deepEqual(outside, []);
    assert.equal(
      await p.locator(".pageMap .more, .mindTile button").count(),
      0,
    );
  };
  const transform = () =>
    p
      .locator(".pageMap .react-flow__viewport")
      .evaluate((n) => n.style.transform);
  await p.getByText("全部平铺", { exact: true }).click();
  await wait();
  await fitCheck(model.all);
  assert.match(p.url(), /map=all/);
  await p.reload();
  await wait();
  await fitCheck(model.all);
  await p.getByText("返回五栏总览", { exact: true }).click();
  await wait();
  await goto("r06-170");
  await wait();
  await fitCheck(model.all.filter((n) => n.slot === 4));
  await btn("放大");
  await wait();
  const view = await transform();
  const middle = p.locator(".mindTile.leaf").nth(29);
  await middle.click();
  await wait();
  assert.equal(await transform(), view);
  assert.equal(await p.locator(".pageMap .mindTile").count(), 60);
  await btn("定位选中节点 · 100%");
  await wait();
  assert.equal(await zoom(), "100%");
  await btn("适应画布");
  await wait();
  await fitCheck(model.all.filter((n) => n.slot === 4));
  await p.locator(".crumbs button").first().click();
  await wait();
  await goto("r06-80");
  await wait();
  await fitCheck(model.all.filter((n) => n.slot === 2));
  await goto("r06-81");
  await wait();
  await p.getByRole("button", { name: "分栏", exact: true }).click();
  await p.locator(".entrybox.picked").waitFor();
  await p.getByRole("button", { name: "思维导图", exact: true }).click();
  await p.locator('.mindTile.selected[data-node="r06-81"]').waitFor();
  await wait();
  const leaf = p.locator(".mindTile.selected");
  const box = await leaf.boundingBox();
  await p.mouse.move(box.x + 30, box.y + 16);
  await p.mouse.down();
  await p.mouse.move(box.x + 70, box.y + 30, { steps: 10 });
  await p.mouse.up();
  await wait();
  assert((await leaf.boundingBox()).x > box.x + 20);
  await btn("恢复自动布局");
  await wait();
  assert(Math.abs((await leaf.boundingBox()).x - box.x) < 5);
  assert.deepEqual(errors, []);
  console.log(
    "mind toggle, horizontal/vertical, fullscreen, zoom, all tabs, every branch, preserved viewport, drag and reset OK",
  );
} finally {
  await browser.close();
}
