import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
const url =
  process.argv[2] || pathToFileURL("output/可转发·去敏工作台.html").href;
const b = await chromium.launch();
try {
  for (const [width, height] of [
    [1280, 720],
    [1440, 900],
    [1024, 768],
    [390, 844],
    [360, 740],
  ]) {
    const p = await b.newPage({ viewport: { width, height } });
    for (const id of ["", "r06-205"]) {
      await p.goto(url + "#platform=Android&batch=r06&entry=" + id);
      await p
        .locator(id ? ".crumbs" : ".mindHeader,.introIA")
        .first()
        .waitFor();
      await p.waitForTimeout(450);
      const text = await p.evaluate(() => {
        const z =
          Number.parseInt(
            document.querySelector(".pageMap .tools span")?.innerText,
          ) / 100;
        const scale = (sel) => {
          let el = document.querySelector(sel);
          return el
            ? +(parseFloat(getComputedStyle(el).fontSize) * z).toFixed(1)
            : null;
        };
        const clipped = [
          ...document.querySelectorAll(
            ".switchIA,.crumbs,.mindTile strong,.mindSub,.mindControls,header,nav",
          ),
        ]
          .filter((t) => t.clientWidth < t.scrollWidth - 1)
          .map((t) => t.className);
        const tabs = [...document.querySelectorAll(".mindTile.tab")].map((el) =>
          el.getBoundingClientRect(),
        );
        return {
          main: scale(".mindTile.leaf strong"),
          sub: scale(".mindTile.leaf .mindSub"),
          overflow: document.body.scrollWidth > innerWidth,
          clipped,
          visible: tabs.filter((t) => t.left >= 0 && t.right <= innerWidth)
            .length,
          cols: document.querySelector(".levels")?.clientHeight,
        };
      });
      console.log(width, id || "home", JSON.stringify(text));
      assert(!text.overflow);
      assert.deepEqual(text.clipped, []);
      if (width >= 920) {
        assert(text.main >= 15 && text.sub >= 12);
        if (!id) assert.equal(text.visible, 5);
      } else if (id) assert(text.cols >= 210);
      if (process.env.QA_DIR)
        await p.screenshot({
          path: process.env.QA_DIR + "/" + width + id + ".png",
        });
    }
    await p.close();
  }
} finally {
  await b.close();
}
