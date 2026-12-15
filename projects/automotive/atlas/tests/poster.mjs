import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
let b = await chromium.launch();
const page = await b.newPage({
  viewport: { width: 2350, height: 900 },
  deviceScaleFactor: 1.5,
});
await page.goto(pathToFileURL("output").href + "/");
await page.setContent(
  '<style>body{margin:0}img{width:100%;display:block}</style><img src="全景信息架构.svg">',
);
console.log(
  await page.evaluate(() => [
    document.documentElement.getBoundingClientRect().height,
    [...document.querySelectorAll("text")]
      .filter(
        (t) =>
          t.getComputedTextLength() > 310 &&
          t.getAttribute("font-size") == "21",
      )
      .map((t) => t.textContent),
  ]),
);
await page.screenshot({ path: "output/全景信息架构.png", fullPage: true });
await page.setViewportSize({ width: 980, height: 900 });
await page.evaluate(() => {
  document.body.style.width = "980px";
  document.documentElement.style.height = "auto";
});
await page.screenshot({
  path: "output/playwright/overview.png",
  fullPage: true,
});
await b.close();
