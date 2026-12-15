import { chromium } from "playwright";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
import { mindTree, branchLayout } from "../src/mind.js";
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
    assert.equal(nodes.filter((n) => n.entry).length, m.all.length);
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
  await goto("r06-80");
  await wait();
  await p.locator(".mindTile.folder button").click();
  await wait();
  assert.equal(await p.locator(".pageMap .leaf").count(), 0);
  await p.locator(".mindTile.folder button").click();
  await wait();
  assert.equal(await p.locator(".pageMap .leaf").count(), 7);
  const list = () => p.locator(".pageMap .leaf strong").allTextContents();
  const first = await list();
  await p.locator(".pageMap .more").filter({ hasText: "下一组" }).click();
  await wait();
  assert.notDeepEqual(await list(), first);
  await p.locator(".pageMap .more").filter({ hasText: "上一组" }).click();
  await wait();
  assert.deepEqual(await list(), first);
  await goto("r06-81");
  await wait();
  await p.getByRole("button", { name: "分栏", exact: true }).click();
  await p.locator(".entrybox.picked").waitFor();
  await p.getByRole("button", { name: "思维导图", exact: true }).click();
  await p.locator('.mindTile.selected[data-node="r06-81"]').waitFor();
  await wait();
  const leaf = p.locator(".mindTile.selected");
  const box = await leaf.boundingBox();
  await p.mouse.move(box.x + 30, box.y + 24);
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
    "mind toggle, horizontal/vertical, fullscreen, zoom, fold, paging, drag and reset OK",
  );
} finally {
  await browser.close();
}
