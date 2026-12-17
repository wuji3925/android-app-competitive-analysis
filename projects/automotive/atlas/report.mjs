import {reviewPages} from "./src/report/review.js";
import { buildPages, pageFields, pageIndex } from "./src/report/page-model.js";
import { pageDiagram } from "./src/report/page-diagram.js";
import { fullMap } from "./src/report/full-map.js";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import assert from "node:assert/strict";
import { build } from "esbuild";
import { compileRoutes } from "./src/evidence.js";
import { routeModel } from "./src/routes.js";
import { frameIndex } from "./src/frames.js";
import { csv } from "./src/model.js";
import {
  roles,
  terms,
  sampleNames,
  notes,
  actionNames,
  plan,
  protocol,
} from "./src/report/content.js";
const load = (name) =>
  JSON.parse(readFileSync("data/" + name + ".json", "utf8"));
const db = load("atlas"),
  scopes = compileRoutes(db, load("navigation")),
  lookup = frameIndex(db);
assert.equal(db.app.version, "3.0.4.260");
assert.equal(db.app.batch, "HIMA-20261215");
const states = new Map(db.states.map((s) => [s.id, s]));
const frames = new Map(db.evidence.map((e) => [e.id, e]));
const batches = {},
  all = [];
for (const [batch, scope] of Object.entries(scopes)) {
  const m = routeModel(scope),
    stats = m.stats();
  const homes = m.roots.map((n) => {
    if (!n.stateId) return null;
    const [duty, ...words] =
      n.entryId === "r06-110"
        ? ["查找补能与维保服务", "扫码充电", "维保服务", "服务门店"]
        : roles[n.label];
    const controls = states.get(n.stateId).controls;
    for (const word of words)
      assert(states.get(n.stateId).controls.includes(word), n.stateId + word);
    return { duty, controls, words: words.map((x) => terms[x] || x) };
  });
  const rows = m.all.map((n) => {
    const { entryId, label, kind, pageId, stateId, parentId, slot, status } = n;
    const root = m.roots.includes(n),
      traced = m.verified(n),
      seen = !!stateId;
    const source = !!n.steps.length,
      partial = source && !traced;
    const category = !seen
      ? "未采到首页"
      : root
        ? "首页可见"
        : traced
          ? "逐边可追溯"
          : partial
            ? "仅录到中段"
            : "缺来源或上游";
    const reason = !seen
      ? "未采到本批首页，不能借用其他批次"
      : root
        ? "已看到首页"
        : traced
          ? "同批次逐边有记录"
          : partial
            ? "仅录到中段，未录到首页如何进入上游"
            : kind === "浮层"
              ? "看到浮层，未录到从哪打开"
              : kind === "页内"
                ? "看到页内状态，未录到怎么切换"
                : "看到页面，未录到从哪进入";
    const record = lookup(n);
    const events = record.events.map((t) => {
      assert.equal(t.revision, batch);
      assert.equal(t.condition, scope.role);
      const ids = t.evidence.map((i) => frames.get(i));
      assert.deepEqual(
        ids.map((e) => e.state),
        [t.source, t.target],
      );
      assert(
        ids.every(
          (e) =>
            e.role === scope.role &&
            e.aliases.some((p) => p.includes("/" + batch + "/screens/")),
        ),
      );
      const ret = n.returns.find((r) => r.id === t.id);
      return {
        id: t.id,
        before: t.source,
        after: t.target,
        frames: t.evidence,
        action:
          actionNames[t.id] || (/^点击 \d/.test(t.action) ? "点击" : t.action),
        back: ret?.label,
      };
    });
    const back = events
      .filter((e) => e.back)
      .map((e) => e.id + " " + e.back)
      .join("、");
    const row = {
      batch,
      frame: record.frames[0]?.id,
      entryId,
      label,
      kind,
      slot,
      tab: m.roots[slot].label,
      pageId,
      stateId,
      parentId,
      status,
      trigger: source ? n.trigger : null,
      seen,
      source,
      traced,
      root,
      category,
      reason,
      back,
      events,
      note: notes[entryId],
      path: traced
        ? m
            .trail(n)
            .map((t) => t.label)
            .join(" / ")
        : null,
      page: seen && !!pageId && ["首页", "页面", "网页"].includes(kind),
    };
    all.push(row);
    return row;
  });
  // Count pages independently of entry coverage. A destination may have several entrances.
  const pages = rows.filter((n) => n.page),
    unique = (a) => new Set(a.map((n) => n.pageId)).size;
  assert.equal(unique(pages), stats.observed);
  assert.equal(unique(pages.filter((n) => n.traced)), stats.pageCount);
  assert.equal(rows.filter((n) => n.seen && !n.traced).length, stats.awaiting);
  const extra = [
    ...scope.excluded.map((id) => [id, "过渡或加载状态，需稳定落点"]),
    ...scope.global.map((x) => [x.stateId, x.label + " · 五栏之外，来源未知"]),
  ];
  batches[batch] = { name: sampleNames[batch], homes, rows, stats, extra };
}
const jobs = plan(batches);
const fields = {
  batch: "采样",
  role: "角色",
  tab: "核查栏（非归属证明）",
  entryId: "入口ID",
  label: "目标",
  kind: "类型",
  pageId: "页面ID",
  stateId: "状态ID",
  frame: "目标帧",
  page: "计入可见页候选",
  seen: "已见画面",
  source: "来源入口已证实",
  traced: "首页逐边可追溯",
  back: "实际返回",
  category: "核查分类",
  reason: "判定原因",
  note: "补充说明",
  path: "可追溯结构",
  events: "操作编号",
};
const yn = (x) => (x ? "是" : "否");
const flat = all.map((r) => ({
  ...r,
  role: batches[r.batch].name,
  page: yn(r.page),
  seen: yn(r.seen),
  source: r.root ? "首页不适用" : yn(r.source),
  traced: yn(r.traced),
  back: r.back || "未录到",
  events: r.events.map((e) => e.id).join(" "),
}));
const checklist = jobs.map((j) => ({
  ...j,
  ids: j.ids.join(" "),
  protocol,
  batch: j.title === "第三栏角色差异" ? "r06、r03 分开" : j.batch,
}));
const books = Object.fromEntries(
  Object.entries(batches).map(([k, b]) => [k, reviewPages(buildPages(db, k, b))]),
);
const files = {
  "页面主表.csv": csv(pageIndex(books), pageFields),
  "汇报证据明细.csv": csv(flat, fields),
  "优先补证清单.csv": csv(checklist, {
    priority: "顺序",
    batch: "核查样本",
    title: "问题",
    condition: "账号与车况",
    record: "原始记录",
    need: "差哪一步",
    impact: "补完可判断",
    ids: "入口ID",
    protocol: "采集方法",
  }),
};
// Use only reviewed display fields. No private notes, media paths or other-role evidence.
const features = {
  domains: db.domains.map(({ id, name }) => ({ id, name })),
  modules: db.modules.map(({ id, name, parent }) => ({ id, name, parent })),
  items: db.functions.map(
    ({ id, name, parent, status, industry, evidence, source }) => {
      assert.equal(source, "r06");
      return { id, name, parent, status, industry, evidence };
    },
  ),
};
const data = JSON.stringify({
  batches,
  jobs,
  files,
  books,
  features,
}).replaceAll("<", "\\u003c");
assert(
  !/竞品知识库|\/Users\/|https?:|data:image|\.(png|webp|jpg)|[a-f0-9]{64}|(?<!\w)1[3-9]\d{9}(?!\w)/i.test(
    data,
  ),
);
const bundle = await build({
  entryPoints: ["src/report/view.jsx"],
  bundle: true,
  write: false,
  outdir: "dist",
  minify: true,
  define: { "process.env.NODE_ENV": '"production"' },
});
const asset = (ext) =>
  bundle.outputFiles.find((f) => f.path.endsWith(ext)).text;
const report = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>鸿蒙智行 · 页面架构汇报版</title><style>${asset(".css")}</style></head><body><div id="root"></div><script type="application/json" id="brief">${data}</script><script>${asset(".js").replace(/<\/script/gi, "<\\/script")}</script></body></html>`;
mkdirSync("output", { recursive: true });
for (const [file, text] of Object.entries({ ...files, "汇报版.html": report }))
  writeFileSync("output/" + file, text);
writeFileSync("output/页面框架.json", JSON.stringify(books, null, 2));
console.log("report", all.length, "entries", jobs.length, "checks");

for (const [batch, b] of Object.entries(batches)) {
  writeFileSync(
    "output/页面层级-" + batch + ".svg",
    pageDiagram(books[batch]).svg,
  );
  const { svg } = fullMap(b);
  writeFileSync("output/全量页面架构-" + batch + ".svg", svg);
}
