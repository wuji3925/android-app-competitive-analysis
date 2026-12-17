import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const b = await chromium.launch(
  process.env.ATLAS_PROXY ? { proxy: { server: process.env.ATLAS_PROXY } } : {},
);
const url = process.argv[2] || pathToFileURL("output/汇报版.html").href;
try {
  for (const [width, height] of [
    [1440, 900],
    [1280, 720],
    [390, 844],
  ]) {
    const p = await b.newPage({
      viewport: { width, height },
      hasTouch: width < 500,
    });
    p.setDefaultTimeout(15000);
    p.on("pageerror", (e) => console.log(e.message.slice(0, 120)));
    await p.goto(url + "#view=home&batch=r03&board=1", { timeout: 45000 });
    await p.locator(".boardView").waitFor();
    await p.locator("[data-mode=business][aria-pressed=true]").waitFor();
    await p.locator('.point[aria-label="热门活动"]').click();
    await p.locator("dialog.bizDetail").waitFor();
    assert.match(
      await p.locator("dialog").textContent(),
      /E72.*线下活动.*E425/,
    );
    await p.keyboard.press("Escape");
    await p.locator("dialog").waitFor({ state: "detached" });
    if (width === 1440 && !process.argv[2]) {
      const [dl] = await Promise.all([
        p.waitForEvent("download"),
        p.locator('[title="下载当前架构 SVG"]').click(),
      ]);
      await dl.saveAs("output/业务主线一页图.svg");
    }
    await p.locator("[data-mode=all]").click();
    await p.locator("[data-mode=all][aria-pressed=true]").waitFor();
    for (const [name, attr, count] of [
      ["页面", "data-page", 178],
      ["功能", "data-feature", 174],
    ]) {
      if (name === "功能") {
        await p.getByRole("button", { name: "功能架构", exact: true }).click();
        await p.locator("[data-feature]").first().waitFor();
      }
      assert.equal(await p.locator("[" + attr + "]").count(), count);
      if (width === 1440) {
        const [dl] = await Promise.all([
          p.waitForEvent("download"),
          p.locator('[title="下载当前架构 SVG"]').click(),
        ]);
        if (!process.argv[2])
          await dl.saveAs("output/" + name + "架构一页图.svg");
        let svg = readFileSync(await dl.path(), "utf8");
        assert.equal(
          await p.evaluate(
            (svg) =>
              new DOMParser()
                .parseFromString(svg, "image/svg+xml")
                .querySelector("parsererror")?.textContent ?? "",
            svg,
          ),
          "",
        );
      }
      const v = p.locator(".boardView"),
        z = p.locator(".percent");
      const rect = await v.boundingBox();
      const x = rect.x + rect.width / 2,
        y = rect.y + rect.height / 2;
      await p.mouse.move(x, y);
      await p.mouse.wheel(0, -150);
      await p.waitForTimeout(220);
      assert.notEqual(await z.innerText(), "100%");
      let style = await v.locator("svg").getAttribute("style");
      await p.mouse.down();
      await p.mouse.move(x + 52, y + 52, { steps: 4 });
      await p.mouse.up();
      await p.waitForTimeout(90);
      assert.notEqual(await v.locator("svg").getAttribute("style"), style);
      assert.equal(await p.locator("dialog").count(), 0);
      await z.click();
      if (width === 390) {
        const session = await p.context().newCDPSession(p);
        const touch = (type, offset) =>
          session.send("Input.dispatchTouchEvent", {
            type,
            touchPoints: offset
              ? [
                  { x: x - offset, y, id: 1 },
                  { x: x + offset, y, id: 2 },
                ]
              : [],
          });
        await touch("touchStart", 32);
        for (const delta of [46, 64, 90, 115]) await touch("touchMove", delta);
        await touch("touchEnd");
        await p.waitForTimeout(150);
        console.log("touch", await z.innerText());
        assert(parseInt(await z.innerText()) > 220);
        await z.click();
      }
      await p.locator("[title=全部折叠]").click();
      await p.locator("[title=全部展开]").click();
      assert.equal(await p.locator("[" + attr + "]").count(), count);
      console.log(width, name, count, "ok");
    }
    await p.close();
  }
} finally {
  await b.close();
}
