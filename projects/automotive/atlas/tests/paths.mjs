import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const b = await chromium.launch(),
  errors = [];
const url = (v) =>
  pathToFileURL("output/" + (v ? "可转发·去敏工作台" : "工作台") + ".html")
    .href;
async function start(safe, width) {
  const p = await b.newPage({
    viewport: { width, height: 900 },
    offline: true,
  });
  p.setDefaultTimeout(3500);
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("request", (r) => {
    if (r.url().startsWith("http")) errors.push("external");
  });
  p.on("dialog", (v) => v.accept());
  await p.goto(url(safe));
  return p;
}
const count = async (p) => {
  await p.locator(".five article,.mindTile.tab").nth(4).waitFor();
  assert.equal(await p.locator(".five article,.mindTile.tab").count(), 5);
};
const node = (p, k) =>
  p
    .locator('[data-node="' + k + '"]')
    .first()
    .click();
const click = (p, n) =>
  p.getByRole("button", { name: n, exact: true }).first().click();
const search = async (p, q) => {
  await p.locator(".search input").fill(q);
  await p.locator(".navresults").waitFor();
};
const back = async (p) => p.locator(".crumbs button").first().click();
async function download(p, act) {
  let [d] = await Promise.all([p.waitForEvent("download"), act()]);
  return await d.path();
}
try {
  for (const safe of [false, true]) {
    const p = await start(safe, 1440);
    await count(p);
    assert.deepEqual(
      await p.locator(".five strong,.mindTile.tab strong").allTextContents(),
      ["发现", "精选", "爱车", "服务", "我的"],
    );
    assert.equal(await p.locator("img").count(), 0);
    await search(p, "预约试驾");
    assert(!(await p.locator(".navresults").innerText()).includes("T62"));
    await p
      .locator(".navresults .row")
      .filter({ hasText: "归属待核" })
      .first()
      .click();
    assert((await p.locator(".infoIA").innerText()).includes("缺入口点击"));
    assert.equal(await p.locator(".trace").count(), 0);
    await back(p);
    await click(p, "未绑车");
    await count(p);
    assert.deepEqual(
      await p.locator(".five strong,.mindTile.tab strong").allTextContents(),
      ["发现", "精选", "购车", "服务", "我的"],
    );
    await search(p, "预约试驾");
    const group = p.locator(".resultgroup").filter({ hasText: "T24" });
    assert.equal(await group.locator(".row").count(), 2);
    assert((await group.innerText()).includes("T62"));
    await group.locator(".row").filter({ hasText: "T24" }).click();
    let detail = await p.locator(".infoIA").innerText();
    assert(detail.includes("T25") && !detail.includes("T63"));
    await p.locator(".crossref button").filter({ hasText: "服务" }).click();
    detail = await p.locator(".infoIA").innerText();
    assert(detail.includes("T63") && !detail.includes("T25"));
    await p.reload();
    assert(p.url().includes("entry=r03-145"));
    assert((await p.locator(".infoIA").innerText()).includes("T62"));
    await back(p);
    await p.getByLabel("采样批次").selectOption("r04");
    await count(p);
    assert.equal(
      await p
        .locator(".rootSub,.mindTile.tab .mindSub")
        .filter({ hasText: "首页待补" })
        .count(),
      4,
    );
    await click(p, "已绑车");
    await node(p, "r06-170");
    for (const [i, records] of [
      [202, ["T1546", "T1547"]],
      [203, ["T1548"]],
      [204, ["T1550", "T1551", "里程和时长缺失"]],
      [205, ["T1558", "T1559", "未录到返回"]],
    ]) {
      await node(p, "r06-" + i);
      for (const str of records)
        assert((await p.locator(".infoIA").innerText()).includes(str), str);
    }
    await p
      .locator(".pageMap .relation-observed path.react-flow__edge-path")
      .nth(3)
      .waitFor({ state: "attached" });
    assert.equal(
      await p
        .locator(".pageMap .relation-observed path.react-flow__edge-path")
        .evaluateAll(
          (edges) =>
            edges.filter(
              (x) => x.getTotalLength() > 0 && x.getAttribute("marker-end"),
            ).length,
        ),
      4,
    );
    await p.locator(".crumbs button").filter({ hasText: "我的预约" }).click();
    assert(p.url().includes("entry=r06-202"));
    if (!safe) {
      await p.locator(".infoIA summary").click();
      await p.locator(".frames button").filter({ hasText: "E1547" }).click();
      await p.locator(".lens img").evaluate((img) => img.decode());
      assert(
        (await p.locator(".lens a").getAttribute("href")).endsWith(
          "/r07/screens/E1547.png",
        ),
      );
      await p.keyboard.press("Escape");
    } else assert.equal(await p.locator("img").count(), 0);
    await back(p);
    await node(p, "r06-110");
    await click(p, "新增入口");
    await p.getByLabel("目的页").selectOption("r06-145");
    await click(p, "保存入口");
    const id = new URL(p.url()).hash.split("entry=")[1];
    assert(id.startsWith("U-"));
    assert(
      (await p.locator(".infoIA").innerText()).includes("人工待核") ||
        (
          await p
            .locator(".entrybox.picked,.mindTile.selected")
            .last()
            .innerText()
        ).includes("人工待核"),
    );
    await click(p, "编辑 / 移动入口");
    await p.getByLabel("所在页").selectOption("r06-170");
    await click(p, "保存入口");
    assert((await p.locator(".crumbs").innerText()).includes("我的"));
    assert(
      (await p.locator(".navline.picked").innerText()).includes("预约试驾"),
    );
    await click(p, "撤销");
    assert((await p.locator(".crumbs").innerText()).includes("服务"));
    await click(p, "重做");
    await p.reload();
    await p.locator('[data-node="' + id + '"]').waitFor();
    await search(p, "预约试驾");
    await p.locator(".navresults .row").filter({ hasText: "人工待核" }).click();
    const file = await download(p, () => click(p, "保存")),
      json = JSON.parse(readFileSync(file));
    const item = json.entries.find((t) => t.entryId === id);
    assert.equal(item.path, "我的 › 预约试驾");
    assert.equal(item.status, "人工待核");
    assert.equal(
      item.pageId,
      json.entries.find((t) => t.entryId === "r03-66").pageId,
    );
    assert(
      !/\.png|\.webp|竞品知识库|github.com|审核备注|个人备注|data:image/.test(
        JSON.stringify(json),
      ),
    );
    await click(p, "导出");
    const svg = readFileSync(
      await download(p, () => click(p, "当前批次全景 · SVG")),
      "utf8",
    );
    assert(svg.includes("人工待核") && !svg.includes("T62"));
    const fresh = await start(!safe, 1440);
    await fresh.locator("input[type=file]").setInputFiles(file);
    await fresh.locator('[data-node="' + id + '"]').waitFor();
    const again = JSON.parse(
      readFileSync(await download(fresh, () => click(fresh, "保存"))),
    );
    assert.deepEqual(again, json);
    await fresh.close();

    for (const port of ["iOS", "WAP", "微信小程序", "HarmonyOS"]) {
      await p.getByLabel("平台", { exact: true }).selectOption(port);
      assert((await p.locator(".noIA").innerText()).includes("未核"));
      assert.equal(await p.locator("[data-node]").count(), 0);
    }
    assert.deepEqual(errors, []);
    console.log(
      safe ? "safe" : "local",
      "role/batch, T24+T62, report, create/move, JSON roundtrip, SVG, 4 ports OK",
    );
    await p.close();
  }
  for (const w of [390, 768, 1280, 1536]) {
    const p = await start(false, w);
    for (const i of [170, 202, 203, 204, 205]) await node(p, "r06-" + i);
    await p.reload();
    assert.equal(await p.locator(".crumbs button").count(), 6);
    await p.locator(".crumbs button").filter({ hasText: "我的预约" }).click();
    assert(p.url().includes("r06-202"));
    await back(p);
    await count(p);
    assert(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    await p.close();
    console.log(w, "breadcrumbs/reload OK");
  }
  assert.deepEqual(errors, []);
} finally {
  await b.close();
}
