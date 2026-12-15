import { chromium } from "playwright";
import { mkdirSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
const path = "output/playwright/汇报版";
mkdirSync(path, { recursive: true });
const url = (name) => pathToFileURL(name).href;
const brief = url("output/汇报版.html"),
  prev = url(
    "../竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v7/site/report.html",
  );
const map = "#platform=Android&batch=r06&map=all";
const browser = await chromium.launch();
try {
  for (const [width, height] of [
    [1440, 900],
    [1280, 720],
    [390, 844],
  ]) {
    const dims = width + "x" + height;
    const ctx = await browser.newContext({
      viewport: { width, height },
      offline: true,
      deviceScaleFactor: 1,
      hasTouch: width < 500,
    });
    ctx.setDefaultTimeout(4500);
    const p = await ctx.newPage(),
      errors = [];
    ctx.on("request", (r) => {
      if (/^https?:/.test(r.url())) errors.push(r.url());
    });
    ctx.on("page", (p) => p.on("pageerror", (e) => errors.push(e.message)));
    p.on("pageerror", (e) => errors.push(e.message));
    const snap = async (page, name) => {
      await page.evaluate(() => document.fonts.ready);
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth),
        width,
        name,
      );
      await page.screenshot({ path: path + "/" + name + "-" + dims + ".png" });
    };
    await p.goto(prev + "#view=home&batch=r03&slot=2");
    await p.locator(".cases").waitFor();
    assert.equal(await p.locator("img").count(), 0);
    await snap(p, "改前");
    await p.goto(url("output/工作台.html") + map);
    await p.locator(".mindTile").nth(147).waitFor();
    await p.reload();
    await p.locator(".mindTile").nth(147).waitFor();
    assert.match(p.url(), /map=all/);
    assert(await p.locator(".briefLink").isVisible());
    assert(
      await p
        .locator("header")
        .evaluate((el) => el.scrollWidth <= el.clientWidth + 1),
    );
    const [q] = await Promise.all([
      ctx.waitForEvent("page"),
      p.locator(".briefLink").click(),
    ]);
    await q.waitForLoadState();
    assert.equal(q.url(), brief);
    const el = (s) => q.locator(s),
      act = (s) => el(s).click();
    const close = async () => {
      await q.keyboard.press("Escape");
      await el("dialog").waitFor({ state: "detached" });
    };
    const jump = async (v) => {
      await el("nav button").filter({ hasText: v }).click();
      await el("nav [aria-current]").filter({ hasText: v }).waitFor();
    };
    const shot = (name) => snap(q, name);
    const stateSaved = () =>
      q.evaluate(() =>
        JSON.stringify([
          Object.entries(localStorage),
          Object.entries(sessionStorage),
        ]),
      );
    const initial = await stateSaved();
    assert.equal(
      await el(
        "img, iframe,input,select,textarea,canvas,form,[contenteditable]",
      ).count(),
      0,
    );
    async function geometry() {
      const failures = await q.evaluate(() => {
        const nodes = [...document.querySelectorAll("[data-key]")].filter(
          (n) => n.offsetWidth,
        );
        const pairs = [];
        for (let i = 0; i < nodes.length; i++) {
          const a = nodes[i].getBoundingClientRect();
          if (a.x < 0 || a.right > innerWidth + 1)
            pairs.push(nodes[i].dataset.key + " offscreen");
          for (const n of nodes.slice(i + 1)) {
            const b = n.getBoundingClientRect();
            if (
              Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 &&
              Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1
            )
              pairs.push([nodes[i].dataset.key, n.dataset.key]);
          }
        }
        return pairs;
      });
      assert.deepEqual(failures, []);
    }
    const wire = async () =>
      el("path[data-source]").evaluateAll((ps) =>
        ps.map((p) => p.dataset.source + "=" + p.dataset.target),
      );
    await el(".boardGrid").waitFor();
    for (const [key, third] of [
      ["r03", "购车"],
      ["r06", "爱车"],
    ]) {
      if (key === "r06") await act(".switch button:first-child");
      await el('.treeTab[data-key^="' + key + '"]')
        .first()
        .waitFor({ state: "attached" });
      assert.deepEqual(await el(".treeTab strong").allTextContents(), [
        "发现",
        "精选",
        third,
        "服务",
        "我的",
      ]);
      assert.equal(await el(".treeTab:visible").count(), width < 500 ? 1 : 5);
      if (width > 500)
        assert(
          await el(".caseLinks").evaluate(
            (e) => e.getBoundingClientRect().bottom <= innerHeight,
          ),
        );
      assert(!/r0[346]|S\d{3}|待核|T\d{2}/.test(await el("body").innerText()));
      await geometry();
      if (key === "r03" && width > 500) {
        const edges = await wire();
        assert.equal(edges.length, 20);
        for (const item of [
          "r03-64=shared",
          "r03-110=shared",
          "r03-110=r03-115",
          "r03-115=r03-119",
          "r03-119=r03-120",
          "r03-181=r03-182",
        ])
          assert(edges.includes(item), item);
        assert.equal(await el(".sharedPage:visible").count(), 1);
      }
      await shot(key === "r03" ? "汇报首屏" : "已绑车");
      if (width < 500)
        for (const i of [0, 1, 3, 4, 2]) {
          await el(".tabstrip button").nth(i).tap();
          await el(".treeTab.ink" + i).waitFor();
          await geometry();
        }
      await act(".treeTab.ink2");
      await el(".branchMap").waitFor();
      await geometry();
      if (key === "r06") {
        assert.equal(await el(".within>div").count(), 3);
        assert.equal(await el(".branchNode").count(), 1);
        assert.equal(await el(".pending[open]").count(), 0);
        await act(".pending summary");
        await act('[data-entry="r06-103"]');
        assert.match(await el("dialog").innerText(), /了解新车/);
        await close();
        await el(".tabstrip button").nth(4).click();
        await el('[data-entry="r06-205"]').waitFor();
        await geometry();
        assert.deepEqual(
          await el(".branchNode small")
            .allTextContents()
            .then((a) => a.map((x) => x.split(" · ")[0])),
          ["一级首页", "二级页面", "页内切换", "三级页面", "浮层"],
        );
        await shot("已绑车我的");
      } else {
        await el('[data-entry="r03-66"]').waitFor();
        await q.reload();
        await el('[data-entry="r03-72"]').waitFor();
        assert.equal(await el('[data-entry^="r06-"]').count(), 0);
        await shot("栏目结构");
        await act('[data-entry="r03-73"]');
        await el('[data-entry="r03-74"]').waitFor();
        await q.reload();
        await el('[data-entry="r03-74"]').waitFor();
        await el(".tabstrip button").nth(3).click();
        await el('[data-entry="r03-120"]').waitFor();
        await geometry();
        await shot("服务层级");
        await act('[data-entry="r03-120"]');
        await el("dialog").waitFor();
        await close();
      }
      await act(".back");
      await el(".caseLinks").waitFor();
    }
    await act(".switch button:last-child");
    if (width < 500) {
      await el(".tabstrip button").nth(2).tap();
      await act(".mobileMerge.on");
    } else await act(".sharedPage");
    await el(".join").waitFor();
    await shot("双入口");
    for (const [i, pattern] of [
      [0, /T24[\s\S]*T25/],
      [1, /T62[\s\S]*T63/],
    ]) {
      await act(".o" + i);
      await el("dialog").waitFor();
      await q.reload();
      await el("dialog").waitFor();
      assert.match(await el("dialog").innerText(), pattern);
      await close();
    }
    await act(".intro .next");
    await el(".chain").waitFor();
    await shot("报告与分享");
    await act(".s3");
    assert.match(await el("dialog").innerText(), /里程、时长缺失/);
    await close();
    await act(".s4");
    assert.match(await el("dialog").innerText(), /未录到关闭返回/);
    assert.equal(await el(".event").count(), 8);
    await close();
    await jump("证据附录");
    await shot("附录");
    for (const [i, counts] of [
      [0, [7, 119, 133, 131, 2, 142]],
      [1, [103, 103, 1, 1, 0, 168]],
      [2, [1, 34, 39, 39, 0, 44]],
    ]) {
      await el(".switch button").nth(i).click();
      for (const [j, k] of [
        "traced",
        "seen",
        "gaps",
        "missing",
        "partial",
        "all",
      ].entries()) {
        await act('[data-list="' + k + '"]');
        await el('[data-list="' + k + '"][aria-pressed=true]').waitFor();
        assert.equal(await el(".record").count(), counts[j], k);
      }
    }
    async function download(file) {
      const [dl] = await Promise.all([
        q.waitForEvent("download"),
        act(".download"),
      ]);
      assert.equal(dl.suggestedFilename(), file);
      assert.deepEqual(
        readFileSync(await dl.path()),
        readFileSync("output/" + file),
      );
    }
    await download("汇报证据明细.csv");
    await jump("补证计划");
    await shot("补证计划");
    await download("优先补证清单.csv");
    assert.equal(await el(".tasks details").count(), 15);
    assert.equal(await stateSaved(), initial);
    await q.goto(brief + "#view=drive&proof=r06-145");
    await el(".join").waitFor();
    assert.equal(await el("dialog").count(), 0);
    assert.match(p.url(), /map=all/);
    assert.equal(await p.locator(".mindTile").count(), 148);
    assert.deepEqual(errors, []);
    console.log(
      dims,
      "100% tree layout, role, branches, proof reload, cases, metrics, CSV downloads, isolation and v6 map OK",
    );
    await ctx.close();
  }
  const p = await browser.newPage({
    viewport: { width: 1920, height: 730 },
    offline: true,
  });
  const preview = (file) =>
    "data:image/png;base64," +
    readFileSync(path + "/" + file + "-1440x900.png").toString("base64");
  await p.setContent(
    `<style>*{box-sizing:border-box}body{margin:0;background:#e8eef7;display:flex;gap:32px;padding:36px;color:#1d3353;font:22px -apple-system,BlinkMacSystemFont,sans-serif}section{width:908px}b{font-size:28px;margin-right:24px}img{margin-top:22px;display:block;width:100%;border-radius:12px;box-shadow:0 6px 24px #122c5510}small{display:block;font-size:17px;color:#41577a;margin-top:14px}</style><section><b>改前</b>栏目职责卡片<img src="${preview("改前")}"><small>v7 汇报版 · 按职责归纳</small></section><section><b>改后</b>五栏页面层级树<img src="${preview("汇报首屏")}"><small>同一未绑车样本 · 可直接读到四级页面和双入口共用页</small></section>`,
  );
  await p.screenshot({ path: path + "/首屏对照.png" });
} finally {
  await browser.close();
}
