import { mindSvg } from "./src/mind.js";
import { compileRoutes } from "./src/evidence.js";
import { routeModel, mapSvg, snapshot } from "./src/routes.js";
import { createHash } from "node:crypto";
import { build } from "esbuild";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { check, listCSV, gapCSV, poster, csv } from "./src/model.js";
const d = check(JSON.parse(readFileSync(process.argv[2] || "data/atlas.json")));
const out = "output/";
mkdirSync(out, { recursive: true });
const save = (name, x) => writeFileSync(out + name, x);
save("全景信息架构.svg", poster(d));
save("信息架构.drawio", poster(d, true));
save("功能清单.csv", listCSV(d));
save("补测任务.csv", gapCSV(d));
save(
  "原始证据索引.csv",
  csv(d.evidence, {
    id: "证据",
    path: "原路径",
    revision: "修订",
    version: "版本",
    role: "身份",
    sha: "SHA256",
    sameAs: "内容相同",
    aliases: "所有文件",
    screen: "页面",
    state: "状态",
  }),
);
for (const k of ["screens", "states", "edges", "journeys", "gaps"])
  save(k + ".json", JSON.stringify(d[k], null, 1));
const result = await build({
  entryPoints: ["src/main.jsx"],
  bundle: true,
  minify: true,
  write: false,
  outdir: "dist",
  define: { "process.env.NODE_ENV": '"production"' },
});
const [css, js] = ["css", "js"].map(
  (ext) => result.outputFiles.find((x) => x.path.endsWith("." + ext)).text,
);
const navigation = JSON.parse(readFileSync("data/navigation.json"));
const scopes = compileRoutes(d, navigation);
for (const [batch, scope] of Object.entries(scopes)) {
  const model = routeModel(scope);
  console.log(batch, model.stats());
  save("页面导图-" + batch + ".svg", mindSvg(model));
  save("五栏全景-" + batch + ".svg", mapSvg(model));
}
save(
  "页面架构.json",
  JSON.stringify(
    snapshot(scopes, [], { batch: "r06", platform: "Android", entryId: "" }),
    null,
    2,
  ),
);
save(
  "导航待补证.csv",
  csv(
    Object.values(scopes).flatMap((scope) => {
      const m = routeModel(scope);
      return m.all
        .filter((n) => !m.verified(n))
        .map((n) => ({
          batch: n.batch,
          role: n.role,
          slot: m.roots[n.slot].label,
          entry: n.entryId,
          label: n.label,
          page: n.pageId,
          state: n.stateId,
          reason:
            n.status === "待补"
              ? "缺首页稳定帧"
              : n.status === "实录"
                ? "已录局部，缺上游连续入口"
                : "缺入口点击前后帧",
          task: "同角色同批次记录入口文案、点击前、稳定落点与实际返回",
        }))
        .concat(
          scope.excluded.map((state) => ({
            batch: scope.batch,
            role: scope.role,
            slot: "独立状态",
            state,
            reason: "过渡或加载状态",
            task: "重采稳定落点",
          })),
          scope.global.map((x) => ({
            batch: scope.batch,
            role: scope.role,
            slot: "五栏之外",
            state: x.stateId,
            page: x.pageId,
            label: x.label,
            reason: "来源未知",
            task: "核对启动来源与落点",
          })),
          scope.batch === "r06"
            ? [
                {
                  batch: "r06",
                  role: scope.role,
                  slot: "我的",
                  entry: "r06-204",
                  state: "S1553",
                  reason: "里程、时长缺失",
                  task: "使用有驾驶数据的记录核验报告",
                },
                {
                  batch: "r06",
                  role: scope.role,
                  slot: "我的",
                  entry: "r06-205",
                  state: "S1559",
                  reason: "返回未录",
                  task: "补录海报关闭、正文退出与返回落点",
                },
              ]
            : [],
        );
    }),
    {
      batch: "采样",
      role: "角色",
      slot: "来源栏",
      entry: "入口ID",
      label: "目标",
      page: "页面ID",
      state: "状态ID",
      reason: "缺口",
      task: "补证要求",
    },
  ),
);

function html(data, media, mode, routes = scopes) {
  const payload = JSON.stringify({
    data,
    media,
    mode,
    routes,
  }).replaceAll("<", "\\u003c");
  return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><title>信息架构工作台 · ${mode === "safe" ? "分享版" : "研究版"}</title><style>${css}</style></head><body><div id="root"></div><script type="application/json" id="data">${payload}</script><script>${js.replace(/<\/script/gi, "<\\/script")}</script></body></html>`;
}
const media = {};
const reviewed =
  d.app.id === "HIMA" &&
  d.app.batch === "HIMA-20261215" &&
  d.app.version === "3.0.4.260";
if (!reviewed) throw Error("需配置该批次私有图片及导航清单");
const dir = ".private/r07-540/",
  manifest = JSON.parse(readFileSync(dir + "index.json"));

for (const e of d.evidence) {
  if (!/^E[0-9]+$/.test(e.id)) continue;
  const x = manifest[e.id];
  if (
    !x ||
    x.path !== e.path.replace(/\/r0[1-6]\/screens\//, "/r07/screens/") ||
    !x.path.endsWith("/r07/screens/" + e.id + ".png")
  )
    throw Error(e.id);
  const path = x.path.split("/").map(encodeURIComponent).join("/"),
    file = x.sha + ".webp";
  if (
    createHash("sha256")
      .update(readFileSync(dir + file))
      .digest("hex") !== x.preview
  )
    throw Error("重新生成预览 " + e.id);
  media[e.id] = ["../../" + path, "../../" + path, x.notification];
}
if (
  Object.keys(media).length !== 1036 ||
  Object.values(media).filter((a) => a[2]).length !== 33
)
  throw Error("检查 r07 清单");
if (!process.argv[2]) await import("./report.mjs");
save("工作台.html", html(d, media, "local"));

// 白名单生成转发版。单独保留结构化导航，省去原图、原始文件标识、个案描述和历史来源。
const S = structuredClone(d);
S.sanitized = true;
delete S.app.source;
delete S.app.batch;
const pick = (x, keys) =>
  Object.fromEntries(keys.split(" ").map((k) => [k, x[k]]));
const ref = Object.fromEntries(
  S.evidence.filter((e) => media[e.id]).map((e, i) => [e.id, "R" + (i + 1)]),
);
const ids = (a) => a.map((x) => ref[x]).filter(Boolean);
S.evidence = S.evidence
  .filter((e) => ref[e.id])
  .map((e) => ({
    ...pick(e, "version platform screen state"),
    id: ref[e.id],
    role: "样本",
  }));
S.states = S.states
  .filter((x) => ids(x.evidence).length)
  .map((x) => ({
    ...pick(x, "id screen tab group domains"),
    evidence: ids(x.evidence),
    state: "已省略个案内容",
    controls: [],
    role: "样本",
  }));
S.screens = S.screens
  .map((s) => ({
    ...pick(s, "id name kind tabs groups"),
    goal: "页面结构",
    evidence: ids(s.evidence),
  }))
  .filter((x) => x.evidence.length);
S.functions = S.functions.map((f) => ({
  ...pick(f, "id parent name goal industry status aliases screens"),
  evidence: ids(f.evidence),
  related: [],
  desc: "分享版仅保留功能目标与核查结果",
  condition: "需在对应条件下复核",
  follow: "对照目标补充连续操作记录",
  role: "样本",
  vehicle: "已省略",
  note: "",
}));
S.entries = [];
S.edges = S.edges.map((x) => ({
  ...pick(x, "id source target direction status"),
  evidence: ids(x.evidence),
  condition: "样本",
  action: x.direction,
}));
S.journeys = S.journeys.map((j) => ({
  ...pick(j, "id name path status start end"),
  role: "样本",
  limit: "仅展示流程结构",
  evidence: ids(j.evidence),
}));
S.gaps = S.functions
  .filter((f) => f.industry && f.status !== "已验证")
  .map((f) => ({
    id: "G-" + f.id.slice(2),
    name: f.name,
    reason: f.status,
    task: f.follow,
    target: f.id,
    evidence: f.evidence,
  }));
const safeTree = structuredClone(scopes);
for (const scope of Object.values(safeTree)) {
  for (const n of scope.items) {
    n.frames = ids(n.frames);
    for (const r of n.returns) r.frames = ids(r.frames);
  }
  for (const g of scope.global) g.frame = ref[g.frame];
}
const safe = html(check(S), {}, "safe", safeTree);
if (
  /微信图片|竞品知识库|github.com\/wuji|data:image\/(png|jpeg|webp)|(?<![a-z0-9])1[3-9]\d{9}(?![a-z0-9])/.test(
    JSON.stringify([S, safeTree]),
  )
)
  throw Error("检查分享内容");
save("可转发·去敏工作台.html", safe);
