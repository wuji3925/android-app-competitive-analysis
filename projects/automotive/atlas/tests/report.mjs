import { chromium } from "playwright";
import { mkdirSync, readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
const path = "output/playwright/汇报版";
mkdirSync(path, { recursive: true });
const url = (name) => pathToFileURL(name).href;
const brief = url("output/汇报版.html"),
  prev = url(
    "../竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v12/site/report.html",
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
    await p.goto(prev + "#view=home&batch=r03&board=1");
    await p.locator(".boardView").waitFor();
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
        "img, iframe,input:not([type=search]),select,textarea,canvas,form,[contenteditable]",
      ).count(),
      0,
    );
    const { books, features } = JSON.parse(await el("#brief").textContent());
    async function boardFit() {
      await q.evaluate(
        () =>
          new Promise((ok) =>
            requestAnimationFrame(() => requestAnimationFrame(ok)),
          ),
      );
      const err = await el(".boardView").evaluate((view) => {
        const rect = view.getBoundingClientRect(),
          svg = view.querySelector("svg").getBoundingClientRect();
        let errors = [],
          seen = [];
        if (
          svg.left < rect.left - 1 ||
          svg.top < rect.top - 1 ||
          svg.right > rect.right + 1 ||
          svg.bottom > rect.bottom + 1
        )
          errors.push("图超出窗口");
        for (const n of view.querySelectorAll(".point")) {
          const a = n.querySelector("rect").getBoundingClientRect(),
            t = n.querySelector("text").getBoundingClientRect();
          if (
            a.left < rect.left - 1 ||
            a.right > rect.right + 1 ||
            a.bottom > rect.bottom + 1 ||
            t.left < a.left - 1 ||
            t.right > a.right + 1
          )
            errors.push(n.textContent + " 超出边界");
          if (
            seen.some(
              (b) =>
                Math.min(a.right, b.right) > Math.max(a.left, b.left) + 0.5 &&
                Math.min(a.bottom, b.bottom) > Math.max(a.top, b.top) + 0.5,
            )
          )
            errors.push(n.textContent + " 重叠");
          seen.push(a);
        }
        return errors;
      });
      assert.deepEqual(err, []);
    }
    await el("[data-mode=business][aria-pressed=true]").waitFor();
    for (const k of ["r03", "r06"]) {
      await act("[data-sample=" + k + "]");
      await el("[data-sample=" + k + "][aria-pressed=true]").waitFor();
      await boardFit();
      await shot(k === "r03" ? "汇报首屏" : "车主主线");
      const diagram = await el(".boardView").textContent();
      assert.match(diagram, /广场.*热门活动.*立即报名.*线下活动 · 位置待核/);
      assert.equal(diagram.includes("视频图集"), k === "r06");
      await act('.point[aria-label="热门活动"]');
      await el("dialog.bizDetail").waitFor();
      await q.reload();
      await el("dialog.bizDetail").waitFor();
      const msg = await el("dialog").textContent();
      assert.match(msg, /用户补充.*城市活动/);
      assert.match(msg, k === "r03" ? /E72.*E425.*E98/ : /E1733.*E1677.*E1666/);
      assert.doesNotMatch(msg, k === "r03" ? /E1733/ : /E72(?![0-9])/);
      await shot(k + "活动");
      await close();
      if (k === "r06") {
        for (const [area, frame] of [
          ["热门话题", "E1757"],
          ["视频图集", "E2021"],
        ]) {
          await act('.point[aria-label="' + area + '"]');
          await el("dialog.bizDetail").waitFor();
          const body = await el("dialog").textContent();
          assert(body.includes(frame) && !body.includes("活动如何分布"));
          await close();
        }
      }
    }
    await act("[data-sample=r03]");
    await el("[data-sample=r03][aria-pressed=true]").waitFor();
    await act("[data-mode=all]");
    await el("[data-mode=all][aria-pressed=true]").waitFor();
    for (const k of ["r03", "r06", "r04"]) {
      await act("[data-sample=" + k + "]");
      await el("[data-sample=" + k + "][aria-pressed=true]").waitFor();
      await boardFit();
      const shown = await el("[data-page]").evaluateAll((a) =>
        a.map((e) => e.dataset.page),
      );
      assert.deepEqual(
        [...new Set(shown)].sort(),
        books[k].pages.map((p) => p.id).sort(),
      );
      assert.equal(shown.length, k === "r03" ? 178 : books[k].pages.length);
      if (k !== "r04")
        assert.deepEqual(
          await el("[data-section-id]").evaluateAll((els) =>
            els.map((n) => n.dataset.sectionId),
          ),
          ["recommend", "updates", "square"],
        );
      const branches = await el("[data-key-id]").evaluateAll((els) => {
        const byId = new Map(els.map((el) => [el.dataset.keyId, el.dataset]));
        return [
          ...new Set(
            els.flatMap((el) => {
              let n = el.dataset;
              if (!n.page) return [];
              let parent = byId.get(n.parent);
              while (parent && !parent.page) parent = byId.get(parent.parent);
              return parent ? [parent.page + "/" + n.page] : [];
            }),
          ),
        ].sort();
      });
      assert.deepEqual(
        branches,
        [
          ...new Set(
            books[k].pages.flatMap((p) =>
              p.visits.filter((v) => v.from).map((v) => v.from + "/" + p.id),
            ),
          ),
        ].sort(),
      );
      assert.equal(await el("[data-depth='1']").count(), 5);
      await shot(
        k === "r03" ? "全量页面" : k === "r06" ? "已绑车" : "独立补采",
      );
      if (k === "r03") {
        const first = el("[data-fold]").first();
        await first.click();
        assert((await el("[data-page]").count()) < 178);
        await first.click();
        assert.equal(await el("[data-page]").count(), 178);
        await act("[title=全部折叠]");
        assert.equal(await el("[data-page]").count(), 5);
        await act("[title=全部展开]");
        await act("[title=放大]");
        assert.equal(await el(".percent").innerText(), "125%");
        await act("[title=适应窗口]");
        await act("[title=全屏]");
        await el(".wideBoard").waitFor();
        await act("[title=退出全屏]");
        if (width < 500) {
          await el(".quickRoots button").first().click();
          assert.notEqual(await el(".percent").innerText(), "100%");
          await shot("手机分支");
          await act("[title=适应窗口]");
        }
        const box = el(".boardSearch input");
        await box.fill("预约试驾");
        await box.press("Enter");
        await el("dialog").waitFor();
        assert.match(await el("dialog").innerText(), /T24[\s\S]*T62/);
        await close();
        await box.fill("");
        await act("[title=适应窗口]");
      }
    }
    await jump("功能架构");
    await el("[data-feature]").first().waitFor();
    await boardFit();
    await shot("功能架构");
    assert.deepEqual(
      await el("[data-feature]").evaluateAll((ns) =>
        ns.map((n) => n.dataset.feature).sort(),
      ),
      features.items.map((f) => f.id).sort(),
    );
    await act("[title=全部折叠]");
    assert.equal(await el("[data-feature]").count(), 0);
    await act("[title=全部展开]");
    await el(".boardSearch input").fill("试驾报告");
    await el(".boardSearch input").press("Enter");
    await el("dialog").waitFor();
    await q.reload();
    await el("dialog").waitFor();
    assert.match(await el("dialog").innerText(), /E1551/);
    await el("dialog button").filter({ hasText: "试驾报告正文" }).click();
    await el("dialog h2").filter({ hasText: "试驾报告正文" }).waitFor();
    await close();
    const [svg] = await Promise.all([
      q.waitForEvent("download"),
      act("[title='下载当前架构 SVG']"),
    ]);
    const file = readFileSync(await svg.path(), "utf8");
    assert.equal(file.match(/data-feature=/g).length, 174);
    assert(!/data:image|<image|<script|\/Users\//.test(file));
    await jump("页面架构");
    await act(".detailBtn");
    for (const [k, i, count] of [
      ["r03", 1, 106],
      ["r06", 0, 123],
      ["r04", 2, 35],
    ]) {
      await el(".switch button").nth(i).click();
      await el(".pageCounts b")
        .getByText(count + " 个页面")
        .or(el(".pageCounts b").filter({ hasText: count + " 个页面" }))
        .first()
        .waitFor();
      assert.equal(await el(".levelTabs button").count(), 5);
      await shot("入口详图-" + k);
      if (k !== "r04") {
        await el(".levelTabs button").first().click();
        await el(".channelTabs button").first().waitFor();
        assert.deepEqual(await el(".channelTabs button").allTextContents(), [
          "推荐",
          "动态",
          "广场",
        ]);
        for (const [key, expected, absent] of [
          [
            "updates",
            k === "r03" ? /最新.*视频卡片/ : /缺同一账号下的切换画面/,
            /官方公告|品牌专区/,
          ],
          [
            "square",
            k === "r03"
              ? /智界.*享界.*尊界.*尚界.*问界.*购车攻略.*文章列表/
              : /热门话题.*视频图集/,
            /官方公告|动态筛选/,
          ],
          [
            "recommend",
            /发布.*消息.*搜索.*点击查看.*立即购车.*官方公告.*热门活动.*智能助手/,
            /购车攻略|动态内容/,
          ],
        ]) {
          const sel = ".channelTabs [data-channel=" + key + "]";
          await act(sel);
          await q.waitForURL((u) => u.hash.includes("channel=" + key));
          await q.reload();
          await el(sel + "[aria-pressed=true]").waitFor();
          const content = await el(".levelSvg").textContent();
          assert.match(content, expected);
          assert.doesNotMatch(content, absent);
          await shot(k + "-" + key);
          if (k === "r03" && key === "square") {
            await el(".levelWindow").evaluate(
              (n) => (n.scrollTop = n.scrollHeight),
            );
            await el(".crumbLine button").first().waitFor();
            await el(".crumbLine button").first().click();
            await el(".crumbLine").waitFor({ state: "detached" });
            assert.equal(
              await el(".levelWindow").evaluate((n) => n.scrollTop),
              0,
            );
          }
          await el(".levelSvg [data-pid]").first().click();
          await el(".pageRecord").waitFor();
          assert.doesNotMatch(await el(".pageRecord").innerText(), absent);
          await close();
        }
      }
      if (k === "r03") {
        assert.equal(await el("[data-channel=v9]").count(), 0);
        assert.match(await el(".levelSvg").textContent(), /H5、V9/);
      }
      const ids = new Set();
      for (let slot = 0; slot <= 5; slot++) {
        if (slot === 5) {
          await act(".allScreens");
          await el(".allScreens[aria-pressed=true]").waitFor();
          assert.equal(await el("[data-ref]").count(), 0);
          ids.clear();
        } else {
          await el(".levelTabs button").nth(slot).click();
          await q.waitForURL((u) => u.hash.includes("slot=" + slot));
          await el(".levelTabs [aria-pressed=true]")
            .filter({ hasText: books[k].tabNames[slot] })
            .waitFor();
        }
        if (k === "r03" && (slot === 2 || slot === 3))
          assert.match(await el(".levelSvg").textContent(), /预约试驾/);
        if (k === "r03" && slot === 2)
          assert.match(
            await el(".levelSvg").textContent(),
            /购车攻略.*智界 V9 专题.*文章列表/,
          );
        const actual = await el(".levelSvg svg").evaluate((svg) => {
          const rect = svg.getBoundingClientRect(),
            errors = [],
            boxes = [];
          for (const g of svg.querySelectorAll("g")) {
            const r = g.querySelector("rect").getBoundingClientRect();
            if (
              r.left < rect.left - 1 ||
              r.right > rect.right + 1 ||
              r.bottom > rect.bottom + 1
            )
              errors.push(g.dataset.pid);
            for (const b of boxes)
              if (
                Math.min(r.right, b.right) > Math.max(r.left, b.left) + 0.2 &&
                Math.min(r.bottom, b.bottom) > Math.max(r.top, b.top) + 0.2
              )
                errors.push(g.dataset.pid + " overlap");
            boxes.push(r);
          }
          for (const t of svg.querySelectorAll("text")) {
            const a = t.getBoundingClientRect();
            if (a.left < rect.left - 1 || a.right > rect.right + 1)
              errors.push(t.textContent);
          }
          return {
            ids: [...svg.querySelectorAll("[data-pid]")].map(
              (g) => g.dataset.pid,
            ),
            errors,
          };
        });
        assert.deepEqual(actual.errors, []);
        actual.ids.forEach((id) => ids.add(id));
        if (slot === 2 || slot === 4) await shot(k + "-位置" + (slot + 1));
      }
      assert.deepEqual([...ids].sort(), books[k].pages.map((p) => p.id).sort());
      const [dl] = await Promise.all([
        q.waitForEvent("download"),
        act(".levelSave"),
      ]);
      assert.deepEqual(
        readFileSync(await dl.path()),
        readFileSync("output/页面层级-" + k + ".svg"),
      );
      if (k === "r04") continue;
      const input = el(".findPage input");
      await input.fill(k === "r03" ? "预约试驾" : "试驾报告正文");
      await input.press("Enter");
      await el(".pageRecord").waitFor();
      await q.reload();
      await el(".pageRecord").waitFor();
      assert.match(
        await el(".pageRecord").innerText(),
        k === "r03"
          ? /T24[\s\S]*T25[\s\S]*T62[\s\S]*T63/
          : /分享海报[\s\S]*关闭返回未录/,
      );
      await shot("页面证据-" + k);
      await close();
      if (k === "r06") {
        await act(".gapsOnly");
        await shot("归属待核");
      }
    }
    await el(".switch button").nth(1).click();
    await el(".pageCounts b").filter({ hasText: "106" }).waitFor();
    await act(".levelActions button[title=全屏]");
    await act(".levelActions button[title=放大]");
    await el(".levelActions button").filter({ hasText: "125%" }).waitFor();
    await act(".levelActions button[title=退出全屏]");
    await act(".ledgerLink");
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

    const batches = JSON.parse(await el("#brief").textContent()).batches;
    for (const [key, idx] of [
      ["r03", 1],
      ["r06", 0],
      ["r04", 2],
    ]) {
      await el(".switch button").nth(idx).click();
      const rows = batches[key].rows;
      const verify = async (slot = null) => {
        const expected = rows.filter((n) => slot == null || n.slot === slot);
        const root = expected.find((n) => n.root);
        await el('.treeTab[data-entry="' + root.entryId + '"]').waitFor({
          state: "attached",
        });
        const actual = await el(".svgTree svg").evaluate((svg) => {
          const bounds = svg.getBoundingClientRect();
          const entries = Array.from(svg.querySelectorAll("[data-entry]"));
          const clipped = [];
          const rects = [];
          for (const n of entries) {
            const r = n.querySelector("rect").getBoundingClientRect();
            if (
              r.top < bounds.top - 1 ||
              r.bottom > bounds.bottom + 1 ||
              r.left < bounds.left - 1 ||
              r.right > bounds.right + 1
            )
              clipped.push(n.dataset.entry);
            for (const a of rects)
              if (
                Math.min(a.right, r.right) - Math.max(a.left, r.left) > 0.5 &&
                Math.min(a.bottom, r.bottom) - Math.max(a.top, r.top) > 0.5
              )
                clipped.push(n.dataset.entry + " overlap");
            rects.push(r);
          }
          return {
            ids: entries.map((n) => n.dataset.entry).sort(),
            clipped,
            edges: Array.from(
              svg.querySelectorAll("path[data-source]"),
              (n) => n.dataset.source + "=" + n.dataset.target,
            ).sort(),
          };
        });
        assert.deepEqual(actual.ids, expected.map((n) => n.entryId).sort());
        assert.deepEqual(
          actual.edges,
          expected
            .filter((n) => n.parentId)
            .map((n) => n.parentId + "=" + n.entryId)
            .sort(),
        );
        assert.deepEqual(actual.clipped, []);
      };
      if (width < 500) await el(".tabstrip button").nth(2).tap();
      await verify(width < 500 ? 2 : null);
      await shot("入口图-" + key);
      if (width < 500)
        for (const i of [0, 1, 3, 4, 2]) {
          await el(".tabstrip button").nth(i).tap();
          await verify(i);
        }
      await act(".scaleTools [aria-pressed]");
      await verify();
      assert(
        await el(".mapSheet").evaluate(
          (e) =>
            e.scrollWidth <= e.clientWidth + 1 &&
            e.scrollHeight <= e.clientHeight + 1,
        ),
      );
      await shot("整图-" + key);
      const [dl] = await Promise.all([
        q.waitForEvent("download"),
        act(".saveMap"),
      ]);
      assert.deepEqual(
        readFileSync(await dl.path()),
        readFileSync("output/全量页面架构-" + key + ".svg"),
      );
      await act(".scaleTools [aria-pressed]");
      if (key === "r04") continue;
      if (key === "r03") {
        await act(".totals button");
        await el(".svgTree .current").waitFor();
        await act(".mapFind button");
        await el(".mapFind input").fill("r03-182");
        if (width < 500)
          assert.equal(
            await el(".tabstrip [aria-pressed=true]").innerText(),
            "我的",
          );
        await act(".svgTree .current[data-entry=r03-182]");
        await el("dialog").waitFor();
        await close();
        await el(".mapFind input").fill("");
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
    await el(".switch button").nth(1).click();
    if (width < 500) await act(".caseLinks button:first-child");
    else await act(".joinCase");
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
    `<style>*{box-sizing:border-box}body{margin:0;background:#e8eef7;display:flex;gap:32px;padding:36px;color:#1d3353;font:22px -apple-system,BlinkMacSystemFont,sans-serif}section{width:908px}b{font-size:28px;margin-right:24px}img{margin-top:22px;display:block;width:100%;border-radius:12px;box-shadow:0 6px 24px #122c5510}small{display:block;font-size:17px;color:#41577a;margin-top:14px}</style><section><b>改前</b>页面架构 · 全量展开<img src="${preview("改前")}"><small>v12 汇报版 · 以页面跳转为主</small></section><section><b>改后</b>页面架构 · 一页总图<img src="${preview("汇报首屏")}"><small>v13 汇报版 · 业务主线与全部层级切换，区分页内内容与跳转</small></section>`,
  );
  await p.screenshot({ path: path + "/首屏对照.png" });
} finally {
  await browser.close();
}
