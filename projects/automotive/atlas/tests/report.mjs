import { chromium } from "playwright";
import { mkdirSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
const path = "output/playwright/汇报版";
mkdirSync(path, { recursive: true });
const url = (name) => pathToFileURL(name).href;
const brief = url("output/汇报版.html"),
  prev = url(
    "../竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v6/site/share.html",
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
    await p.goto(prev + map);
    await p.locator(".mindTile").nth(147).waitFor();
    await p.waitForTimeout(500);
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
    for (const [key, third] of [
      ["r06", "爱车"],
      ["r03", "购车"],
    ]) {
      if (key === "r03") await act(".switch button:last-child");
      await el('.card[data-id^="' + key + '"]')
        .first()
        .waitFor({ state: "attached" });
      assert.deepEqual(await el(".card strong").allTextContents(), [
        "发现",
        "精选",
        third,
        "服务",
        "我的",
      ]);
      assert.equal(await el(".card:visible").count(), width < 500 ? 1 : 5);
      assert.equal(
        await el(".words>span:visible").count(),
        width < 500 ? 3 : 15,
      );
      assert(
        await el(".cases").evaluate(
          (e) => e.getBoundingClientRect().bottom <= innerHeight,
        ),
      );
      assert(!/r0[346]|S\d{3}|待核|T\d{2}/.test(await el("body").innerText()));
      await shot(key === "r06" ? "汇报首屏" : "未绑车");
      if (width < 500) {
        for (let i = 0; i < 5; i++) {
          await el(".tabstrip button").nth(i).tap();
          await el(".card.tone" + i).waitFor();
        }
      }
      if (width < 500) await el(".tabstrip button").nth(2).tap();
      await act(".card.tone2");
      await el(".groups").waitFor();
      if (key === "r06") {
        assert.equal(await el(".groups .row").count(), 0);
        assert.equal(await el(".pending[open]").count(), 0);
        await act(".pending summary");
        await act('[data-entry="r06-103"]');
        assert.match(await el("dialog").innerText(), /了解新车/);
        await close();
      } else {
        await el('[data-entry="r03-66"]').waitFor();
        await q.reload();
        await el('[data-entry="r03-66"]').waitFor();
        assert.equal(await el('[data-entry^="r06-"]').count(), 0);
        await shot("栏目结构");
      }
      await act(".back");
      await el(".cases").waitFor();
    }
    await act(".cases button:first-child");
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
      "100% overview, role, slot, proof reload, cases, metrics, CSV downloads, isolation and v6 map OK",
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
    `<style>*{box-sizing:border-box}body{margin:0;background:#e8eef7;display:flex;gap:32px;padding:36px;color:#1d3353;font:22px -apple-system,BlinkMacSystemFont,sans-serif}section{width:908px}b{font-size:28px;margin-right:24px}img{margin-top:22px;display:block;width:100%;border-radius:12px;box-shadow:0 6px 24px #122c5510}small{display:block;font-size:17px;color:#41577a;margin-top:14px}</style><section><b>原工作台</b>审计全图 · 保留<img src="${preview("改前")}"><small>v6 无图版 · map=all · 同批全部入口，适合放大逐项核查</small></section><section><b>新增汇报版</b>五栏分工 · 只读<img src="${preview("汇报首屏")}"><small>同一已绑车样本 · 每栏三项代表能力，按需查看路径和依据</small></section>`,
  );
  await p.screenshot({ path: path + "/首屏对照.png" });
} finally {
  await browser.close();
}
