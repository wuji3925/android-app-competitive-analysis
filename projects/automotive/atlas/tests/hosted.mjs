import { frameIndex } from "../src/frames.js";
import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const url = new URL("./", process.argv[2]).href;
const browser = await chromium.launch(
  process.env.ATLAS_PROXY ? { proxy: { server: process.env.ATLAS_PROXY } } : {},
);
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 880 },
    permissions: ["clipboard-write", "clipboard-read"],
  });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  const response = await page.goto(url, {
    waitUntil: "domcontentloaded",
    timeout: 35000,
  });
  assert.equal(response.status(), 200);
  const $ = (s) => page.locator(s);
  const quick = page.getByLabel("重点路径");
  await $(".mindTile.tab").nth(4).waitFor();
  const data = await $("#data").textContent();
  const local = readFileSync("output/可转发·去敏工作台.html", "utf8")
    .split('id="data">')[1]
    .split("</script>")[0];
  const { online, media, ...core } = JSON.parse(data);
  assert(online);
  const reportURL = new URL("report.html", url).href;
  const link = $(".briefLink");
  assert.equal(await link.evaluate((a) => a.href), reportURL);
  const [report] = await Promise.all([
    page.waitForEvent("popup"),
    link.click(),
  ]);
  report.setDefaultTimeout(12000);
  report.on("pageerror", (err) => errors.push(err.message));
  await report.locator(".atlasBoard").waitFor();
  await report.locator("[data-mode=business][aria-pressed=true]").waitFor();
  await report.locator('.point[aria-label="热门活动"]').click();
  await report.locator("dialog.bizDetail").waitFor();
  assert.match(
    await report.locator("dialog").textContent(),
    /E72.*线下活动.*E425/,
  );
  await report.keyboard.press("Escape");
  await report.locator("dialog").waitFor({ state: "detached" });
  await report.locator("[data-mode=all]").click();
  await report.locator("[data-mode=all][aria-pressed=true]").waitFor();
  assert.equal(await report.locator("[data-page]").count(), 178);
  await report
    .locator("header nav button")
    .filter({ hasText: "功能架构" })
    .click();
  await report.locator("[data-feature]").first().waitFor();
  assert.equal(await report.locator("[data-feature]").count(), 174);
  await report
    .locator("header nav button")
    .filter({ hasText: "页面架构" })
    .click();
  await report.locator("[data-sample=r03]").click();
  await report.locator("[data-sample=r03][aria-pressed=true]").waitFor();
  await report.locator(".detailBtn").click();
  await report.locator(".levelTabs").waitFor();
  assert.deepEqual(
    await report.locator(".channelTabs button").allTextContents(),
    ["推荐", "动态", "广场"],
  );
  await report.locator("[data-channel=square]").click();
  await report.locator(".levelSvg [data-section=square]").first().waitFor();
  assert.match(
    await report.locator(".levelSvg").textContent(),
    /购车攻略.*智界 V9 专题/,
  );
  await report.locator(".allScreens").click();
  await report.locator(".allScreens[aria-pressed=true]").waitFor();
  assert.equal(
    await report
      .locator("[data-pid]")
      .evaluateAll((els) => new Set(els.map((e) => e.dataset.pid)).size),
    106,
  );
  await report.locator(".findPage input").fill("预约试驾");
  await report.locator(".findPage input").press("Enter");
  await report.locator(".pageRecord").waitFor();
  assert.match(await report.locator("dialog").innerText(), /T24[\s\S]*T62/);
  await report.keyboard.press("Escape");
  await report.locator(".pageRecord").waitFor({ state: "detached" });
  await report.locator(".ledgerLink").click();
  await report.locator(".caseLinks").waitFor();
  assert.equal(report.url().split("#")[0], reportURL);
  assert.equal(
    await report.locator("img, #data, form, input:not([type=search])").count(),
    0,
  );
  assert.equal(await report.locator(".treeTab:visible").count(), 5);
  assert.equal(
    await report
      .locator("path[data-target=r03-66],path[data-target=r03-145]")
      .count(),
    2,
  );
  assert.equal(await report.locator(".svgTree [data-entry]").count(), 168);
  await report.locator(".treeTab.ink3").click();
  await report.locator('[data-entry="r03-120"]').waitFor();
  await report.locator(".back").click();
  await report.locator(".switch button").first().click();
  await report.locator(".treeTab.ink2").filter({ hasText: "爱车" }).waitFor();
  await report.locator(".switch button").nth(1).click();
  await report.locator(".treeTab.ink2").filter({ hasText: "购车" }).waitFor();
  await report.locator(".caseLinks button").first().click();
  await report.locator(".o1").click();
  await report.reload({ waitUntil: "domcontentloaded" });
  assert.match(await report.locator("dialog").innerText(), /T62[\s\S]*T63/);
  await report.keyboard.press("Escape");
  await report.setViewportSize({ width: 390, height: 844 });
  await report.locator(".intro .next").click();
  await report.locator(".s4").click();
  assert.match(await report.locator("dialog").innerText(), /未录到关闭返回/);
  await report.keyboard.press("Escape");
  await report.locator(".brand").click();
  await report.locator(".detailBtn").click();
  await report.locator(".ledgerLink").click();
  await report.locator(".svgTree").waitFor();
  assert.equal(await report.locator(".treeTab:visible").count(), 1);
  assert.equal(await report.locator(".tabstrip button:visible").count(), 5);
  await report.close();
  console.log("Independent report link, role, deep link, evidence, phone OK");
  assert.deepEqual({ ...core, media: {} }, JSON.parse(local));
  const lookup = frameIndex(core.data);
  let seen = 0,
    missing = 0;
  for (const r of Object.values(core.routes)) {
    for (const n of r.items) {
      const { frames } = lookup(n);
      if (!n.stateId) {
        assert.equal(n.status, "待补");
        missing++;
        continue;
      }
      assert.equal(frames[0].state, n.stateId);
      for (const f of frames)
        assert.match(media[f.id][0], /^p\/[a-f0-9]{32}\.webp$/);
      seen++;
    }
  }
  assert.equal(seen, 350);
  assert.equal(missing, 4);
  assert.equal(Object.values(media).filter((x) => x[2]).length, 11);
  const verify = async (state) => {
    const id = core.data.evidence.find((e) => e.state === state).id;
    const img = $(".screenDeck img");
    await img.waitFor();
    assert.equal(await img.getAttribute("src"), media[id][0]);
    await img.evaluate((el) => el.decode());
    assert(
      await img.evaluate((el) => {
        const box = el.getBoundingClientRect();
        return (
          el.naturalWidth >= 530 && box.top >= 0 && box.bottom <= innerHeight
        );
      }),
    );
  };
  assert.equal(await $(".mindTile.tab").count(), 5);
  const capture = async (name) => {
    if (process.env.QA_DIR) {
      await page.waitForTimeout(400);
      await page.screenshot({ path: process.env.QA_DIR + "/" + name + ".png" });
    }
  };
  await capture("home");
  const pause = () => page.waitForTimeout(400);
  const tool = (title) => $('.pageMap .tools [title="' + title + '"]').click();
  await page.getByText("全部平铺", { exact: true }).click();
  await pause();
  assert.equal(await $(".mindTile[data-node]").count(), 142);
  assert.equal(await $(".mindTile.tab").count(), 5);
  assert.match(page.url(), /map=all/);
  const zoomText = () => $(".pageMap .tools span").innerText();
  const initialScale = await zoomText();
  await $('[data-node="r06-205"]').click();
  await verify("S1559");
  await pause();
  assert.equal(await zoomText(), initialScale);
  const rect = await $(".pageMap").boundingBox();
  const selected = await $(".mindTile.selected").boundingBox();
  assert(selected.x + selected.width / 2 <= rect.x + rect.width);
  await $(".crumbs button").first().click();
  await pause();
  await $('[data-node="r06-170"]').first().click();
  await verify("S1544");
  await pause();
  assert.equal(await $(".mindTile[data-node]").count(), 59);
  await tool("全屏");
  await pause();
  await $('[data-node="r06-205"]').dblclick();
  await pause();
  assert.equal(await zoomText(), "100%");
  await $(".fullShot").click();
  await $(".lens img").evaluate((i) => i.decode());
  await page.keyboard.press("Escape");
  await tool("全屏");
  await pause();
  assert.equal(await $(".mindTile[data-node]").count(), 59);
  await $('[data-node="r06-202"]').first().click();
  await verify("S1547");
  const choose = async (id) => {
    await quick.selectOption(id);
    await page.waitForURL((u) => u.hash.includes("entry=" + id));
  };
  await choose("r06-145");
  await verify("S1841");
  await page.getByLabel("下一幅画面").click();
  await verify("S1794");
  assert.match(await $(".pairIA").innerText(), /S1794[^]*S1841/);
  assert.equal(await $(".trace").count(), 0);
  await choose("r06-103");
  assert.match(await $(".pairIA").innerText(), /S1897[^]*S1900/);
  await choose("r06-205");
  await verify("S1559");
  await $(".screenOpen").click();
  await $(".lens img").evaluate((i) => i.decode());
  await page.getByLabel("下一张截图").click();
  await $(".lens img").evaluate((i) => i.decode());
  await page.keyboard.press("ArrowLeft");
  assert.match(await $(".lensNav").innerText(), /S1559/);
  await page.keyboard.press("Escape");
  assert.match(
    await $(".infoIA").innerText(),
    /未录到返回[^]*点击分享试驾报告[^]*等待半屏海报预览/,
  );
  await capture("report");
  const menu = () => $(".export>button").click();
  await menu();
  await page.getByText("复制当前路径链接（含截图）", { exact: true }).click();
  assert.equal(
    await page.evaluate(() => navigator.clipboard.readText()),
    page.url(),
  );
  await menu();
  const [download] = await Promise.all([
    page.waitForEvent("download", { timeout: 20000 }),
    $(".offline").click(),
  ]);
  assert(
    readFileSync(await download.path()).equals(
      readFileSync("output/鸿蒙智行·去敏分享包.zip"),
    ),
  );
  await page.getByRole("button", { name: "未绑车", exact: true }).click();
  await choose("r03-66");
  await verify("S24");
  assert.match(await $(".infoIA").innerText(), /T24[^]*T25/);
  await choose("r03-145");
  await verify("S62");
  assert.match(await $(".infoIA").innerText(), /T62[^]*T63/);
  await page.setViewportSize({ width: 390, height: 830 });
  await page.reload({ waitUntil: "domcontentloaded" });
  await $(".mobileInfo").waitFor();
  assert((await page.url()).includes("entry=r03-145"));
  await verify("S62");
  await capture("mobile");
  await $(".screenOpen").click();
  await $(".lens img").evaluate((i) => i.decode());
  await page.getByLabel("关闭截图").click();
  await $(".crumbs button").first().click();
  assert.equal(await $(".five article").count(), 5);
  await page.getByRole("button", { name: "思维导图", exact: true }).click();
  await pause();
  await $(".mindTile.tab").last().click();
  await pause();
  assert.equal(await $(".mindTile[data-node]").count(), 68);
  await tool("放大");
  await pause();
  await $(".crumbs button").first().click();
  await page.getByRole("button", { name: "分栏", exact: true }).click();
  await page.getByLabel("采样批次").selectOption("r04");
  await $('[data-node="r04-0"]').first().click();
  assert.equal(await $(".screenDeck img").count(), 0);
  await $(".missingShot").waitFor();
  await page.goto(url + "share.html#platform=Android&batch=r06&entry=r06-205", {
    waitUntil: "domcontentloaded",
    timeout: 30000,
  });
  await $(".mobileInfo").waitFor();
  assert.equal(await $("img").count(), 0);
  assert.deepEqual(JSON.parse(await $("#data").textContent()).media, {});
  assert.deepEqual(errors, []);
  console.log(
    url,
    "spread + fullscreen + mobile map, 350 matched, 4 missing, zoom, mobile and safe split, five tabs, paired states, T24/T62, report, copy, ZIP byte match, mobile URL + home OK",
  );
} finally {
  await browser.close();
}
