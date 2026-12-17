import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const browser = await chromium.launch(
  process.env.ATLAS_PROXY ? { proxy: { server: process.env.ATLAS_PROXY } } : {},
);
const url = process.argv[2] || pathToFileURL("output/汇报版.html").href;
const books = JSON.parse(readFileSync("output/页面框架.json", "utf8"));
try {
  for (const [width, height] of [
    [1440, 900],
    [1280, 720],
    [390, 844],
  ]) {
    const tab = await browser.newPage({
      viewport: { width, height },
      hasTouch: width < 500,
    });
    tab.setDefaultTimeout(6000);
    const errors = [];
    tab.on("pageerror", (e) => errors.push(e.message));
    await tab.goto(url + "#view=home&board=1&scope=review&batch=r03", {
      timeout: 45000,
    });
    const buttons = tab.locator("[data-reviewed]");
    const modal = tab.locator("dialog[open]");
    for (const k of ["r03", "r04", "r06"]) {
      const pages = books[k].pages;
      await tab.locator('.reviewIndex [data-sample="' + k + '"]').click();
      await tab.waitForFunction(
        (n) => document.querySelectorAll("[data-reviewed]").length === n,
        pages.length,
      );
      assert.deepEqual(
        (
          await buttons.evaluateAll((ns) => ns.map((n) => n.dataset.reviewed))
        ).sort(),
        pages.map((p) => p.id).sort(),
      );
      assert.equal(await tab.locator(".laneGrid .reviewLane").count(), 5);
      assert(
        await tab.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
      if (!process.argv[2])
        await tab.screenshot({
          path: "output/playwright/汇报版/逐页复核-" + k + "-" + width + ".png",
        });
      if (width === 1440)
        for (const p of pages) {
          await tab
            .locator('[data-reviewed="' + p.id + '"]')
            .evaluate((b) => b.click());
          const text = await modal.textContent();
          for (const s of [
            p.title,
            p.anchor,
            p.review.coverage,
            ...p.areas.flatMap((a) => [a.frame, ...a.labels]),
          ])
            assert(text.includes(s), p.id + " " + s);
          assert.equal(await modal.locator("img,video").count(), 0);
          await tab.keyboard.press("Escape");
          await modal.waitFor({ state: "detached" });
        }
      if (width === 390) {
        for (let slot = 0; slot < 5; slot++) {
          await tab.locator(".laneTabs button").nth(slot).click();
          assert(
            await tab
              .locator('.currentLane[data-lane="' + slot + '"]')
              .isVisible(),
          );
        }
      }
      const filter = tab.locator(".reviewFilter button");
      for (const segment of ["有下段", "见列表末尾", "下段未见"]) {
        await filter.filter({ hasText: segment }).click();
        assert.equal(
          await buttons.count(),
          pages.filter((p) =>
            segment === "有下段"
              ? p.review.down.length > 0
              : p.review.segment === segment,
          ).length,
        );
      }
      await filter.first().click();
      console.log(
        k,
        width,
        pages.length,
        width === 1440 ? "page details verified" : "records verified",
      );
    }
    await tab.locator(".reviewIndex input").fill("电池预热");
    const target = books.r06.pages.find((p) => p.anchor === "E2283");
    await tab.locator('[data-reviewed="' + target.id + '"]').click();
    assert((await modal.textContent()).includes("E2284"));
    await tab.reload({ timeout: 45000 });
    assert((await modal.textContent()).includes("E2284"));
    await tab.keyboard.press("Escape");
    await modal.waitFor({ state: "detached" });
    assert.equal(
      await tab.locator(".reviewIndex input").inputValue(),
      "电池预热",
    );
    assert.deepEqual(errors, []);
    await tab.close();
  }
} finally {
  await browser.close();
}
