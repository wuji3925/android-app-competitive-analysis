import { chromium } from "playwright";
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
const browser = await chromium.launch();
try {
  for (const [mode, path] of [
    ["local", "output/工作台.html"],
    ["safe", "output/可转发·去敏工作台.html"],
    ["owner", "dist/index.html"],
  ]) {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 900 },
      offline: true,
    });
    page.setDefaultTimeout(4500);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("request", (r) => {
      if (r.url().startsWith("http")) errors.push("external");
    });
    await page.goto(pathToFileURL(path).href);
    let loc = (x) => page.locator(x),
      btn = (x) =>
        page.getByRole("button", { name: x, exact: true }).first().click();
    const card = (i) => loc('[data-node="' + i + '"]').click();
    await loc(".five").waitFor();
    assert.deepEqual(await loc(".five strong").allTextContents(), [
      "发现",
      "精选",
      "爱车",
      "服务",
      "我的",
    ]);
    if (mode === "safe") assert.equal(await loc("img").count(), 0);
    else {
      const src = await loc(".phone img").evaluateAll((a) =>
        a.map((i) => i.getAttribute("src")),
      );
      assert.equal(src.length, 5);
      if (mode === "local")
        assert(src.every((p) => p.includes("/r07/screens/")));
      for (let i = 0; i < 5; i++)
        await loc(".phone img")
          .nth(i)
          .evaluate((i) => i.decode());
      await loc(".phone").first().click();
      assert(
        (await loc(".lens a").getAttribute("href")).includes(
          "/r07/screens/E1711.png",
        ),
      );
      await page.keyboard.press("Escape");
    }
    await btn("未绑车");
    await card(64);
    await card(66);
    assert((await loc(".point").innerText()).includes("T24"));
    await loc(".crumbs button").first().click();
    await card(110);
    await card(145);
    assert((await loc(".point").innerText()).includes("T62"));
    await btn("已绑车");
    await loc(".crumbs button").first().click();
    for (const k of [170, 202, 203, 204, 205]) await card(k);
    assert.equal(await loc(".crumbs button").count(), 6);
    await btn("上一级");
    assert.equal(await loc(".point h1").innerText(), "试驾报告正文");
    await btn("相邻跳转");
    await loc(".tile.page").first().waitFor();
    await btn("返回层级");
    await btn("底部导航全景图");
    await loc(".poster img").evaluate((x) => x.decode());
    await page.keyboard.press("Escape");
    await btn("功能架构");
    await loc(".tile.domain").first().waitFor();
    assert.equal(await loc(".tile.domain").count(), 10);
    await loc(".search input").fill("试驾报告");
    await loc(".results>div:not(.navresults) .row")
      .filter({ hasText: "试驾报告" })
      .first()
      .click();
    await btn("编辑功能");
    await page.getByLabel("审核备注").fill("本地回归");
    await btn("保存修改");
    await page.reload();
    await loc(".search input").fill("试驾报告");
    await loc(".results>div:not(.navresults) .row").first().click();
    await page.getByText("本地回归", { exact: true }).waitFor();
    await btn("编辑功能");
    await btn("拆分新项");
    await btn("保存修改");
    await page.getByText("试驾报告 · 拆分", { exact: true }).first().waitFor();
    await btn("撤销");
    await btn("重做");
    await btn("撤销");
    let [dl] = await Promise.all([page.waitForEvent("download"), btn("保存")]);
    let file = await dl.path();
    assert(
      JSON.parse(readFileSync(file)).data.functions.some(
        (x) => x.note === "本地回归",
      ),
    );
    page.once("dialog", (a) => a.accept());
    await loc("input[type=file]").setInputFiles(file);
    await btn("页面架构");
    await card(0);
    await card(2);
    await btn("新增跳转");
    await page.getByLabel("触发动作").fill("人工核对");
    await page.getByLabel("终点").selectOption({ index: 2 });
    await btn("保存修改");
    await loc(".edge").filter({ hasText: "人工核对" }).first().waitFor();
    await btn("任务流程");
    await loc(".tile.page").first().waitFor();
    await btn("截图地图");
    await loc(".gallery button").first().click();
    if (mode !== "safe") {
      await loc(".photo img").waitFor();
      assert(
        await loc(".photo img").evaluate(
          (x) => x.complete && x.naturalWidth > 0,
        ),
      );
      await loc(".photo").click();
      await page.keyboard.press("Escape");
    } else assert.equal(await loc("img").count(), 0);
    await btn("覆盖矩阵");
    assert.equal(await loc("tbody tr").count(), 174);
    await loc(".bar select").selectOption("已验证");
    assert.equal(await loc("tbody tr").count(), 66);
    await btn("全景信息架构图");
    await loc(".dialog.poster img").waitFor();
    await page.keyboard.press("Escape");
    await btn("功能架构");
    await btn("放大");
    await btn("切换横纵布局");
    await btn("全屏");
    await btn("全屏");
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload();
    await loc(".five").waitFor();
    await card(80);
    await btn("上一级");
    await loc(".five").waitFor();
    assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth));
    await page.screenshot({
      path: "output/playwright/mobile-" + mode + ".png",
    });
    assert.deepEqual(errors, []);
    console.log(mode, "OK");
    await page.close();
  }
} finally {
  await browser.close();
}
