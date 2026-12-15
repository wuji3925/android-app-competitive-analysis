import { createHash } from "node:crypto";
import { build } from "esbuild";
import {
  mkdirSync,
  readFileSync,
  writeFileSync,
  copyFileSync,
  rmSync,
} from "node:fs";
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
const navSvg = readFileSync(out + "鸿蒙智行·底部导航全景.svg", "utf8");
function html(data, media, mode, tree = navigation, overview = navSvg) {
  const payload = JSON.stringify({
    data,
    media,
    mode,
    tree,
    overview,
  }).replaceAll("<", "\\u003c");
  return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><title>信息架构工作台 · ${mode === "safe" ? "分享版" : "研究版"}</title><style>${css}</style></head><body><div id="root"></div><script type="application/json" id="data">${payload}</script><script>${js.replace(/<\/script/gi, "<\\/script")}</script></body></html>`;
}
let media = {},
  hosted = {};
rmSync("dist", { force: true, recursive: true });
mkdirSync("dist/p", { recursive: true });
const reviewed =
  d.app.id === "HIMA" &&
  d.app.batch === "HIMA-20261215" &&
  d.app.version === "3.0.4.260";
if (!reviewed) throw Error("需配置该批次私有图片及导航清单");
const dir = ".private/r07-540/",
  manifest = JSON.parse(readFileSync(dir + "index.json"));
const revision = "217f2737cb30c6c33e2d834b90249d558519246d";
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
  copyFileSync(dir + file, "dist/p/" + file);
  hosted[e.id] = [
    "p/" + file,
    `https://github.com/wuji3925/android-app-competitive-analysis/blob/${revision}/projects/automotive/${path}`,
    x.notification,
  ];
}
if (
  Object.keys(media).length !== 1036 ||
  Object.values(media).filter((a) => a[2]).length !== 33
)
  throw Error("检查 r07 清单");
save("工作台.html", html(d, media, "local"));
writeFileSync("dist/index.html", html(d, hosted, "owner"));
// 白名单生成转发版。单独保留结构化导航，省去原图、原始文件标识、个案描述和历史来源。
const S = structuredClone(d);
S.sanitized = true;
delete S.app.source;
delete S.app.batch;
const pick = (x, keys) =>
  Object.fromEntries(keys.split(" ").map((k) => [k, x[k]]));
const ref = Object.fromEntries(
  S.evidence.filter((e) => hosted[e.id]).map((e, i) => [e.id, "R" + (i + 1)]),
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
const safeTree = navigation.map((n) => ({
  ...n,
  anchors: ids(n.anchors),
  code: ref[n.code] || n.code,
}));
const safeSvg = navSvg
  .replace(/(?<![#A-Za-z0-9])E[0-9]+(?![A-Za-z0-9])/g, (x) => ref[x] || x)
  .replace("E 为截图", "R 为画面索引");
const safe = html(check(S), {}, "safe", safeTree, safeSvg);
save("底部导航·去敏.svg", safeSvg);
if (
  /微信图片|竞品知识库|github.com\/wuji|data:image\/(png|jpeg|webp)|(?<![a-z0-9])1[3-9]\d{9}(?![a-z0-9])/.test(
    JSON.stringify([S, safeTree, safeSvg]),
  )
)
  throw Error("检查分享内容");
save("可转发·去敏工作台.html", safe);

writeFileSync("dist/share.html", safe);
