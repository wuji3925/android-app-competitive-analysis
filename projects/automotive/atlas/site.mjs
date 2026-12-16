// Build a separate online artifact from the sanitized HTML and the reviewed r07 previews.
// Only copy media actually referenced by page navigation. Never copy the research HTML.
import {
  readFileSync,
  writeFileSync,
  mkdirSync,
  copyFileSync,
  mkdtempSync,
} from "node:fs";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { frameIndex } from "./src/frames.js";
const html = readFileSync("output/可转发·去敏工作台.html", "utf8");
const payload = (h) => h.split('id="data">')[1].split("</script>")[0];
const safe = JSON.parse(payload(html));
assert.equal(safe.mode, "safe");
assert.deepEqual(safe.media, {});
const research = JSON.parse(
  payload(readFileSync("output/工作台.html", "utf8")),
);
const lookup = frameIndex(safe.data),
  original = frameIndex(research.data);
const ref = new Map(
  research.data.evidence
    .filter((e) => research.media[e.id])
    .map((e, i) => ["R" + (i + 1), e]),
);
const dir = ".private/r07-540/",
  files = JSON.parse(readFileSync(dir + "index.json"));
const dest = mkdtempSync(".private/online-");
mkdirSync(dest + "/p");
const hash = (buf) => createHash("sha256").update(buf).digest("hex");
let total = 0,
  missing = 0;
function add(id, source, batch) {
  const e = ref.get(id);
  assert(
    e &&
      e.id === source &&
      e.aliases.some((a) => a.includes("/" + batch + "/screens/")),
  );
  if (safe.media[id]) return;
  const x = files[source];
  assert.equal(research.media[source][2], x.notification);
  assert.equal(
    decodeURIComponent(research.media[source][0]),
    "../../" + x.path,
  );
  const buf = readFileSync(dir + x.sha + ".webp");
  assert.equal(hash(buf), x.preview);
  const url = "p/" + x.preview.slice(0, 32) + ".webp";
  writeFileSync(dest + "/" + url, buf);
  safe.media[id] = [url, url, x.notification];
}
for (const [batch, scope] of Object.entries(safe.routes)) {
  const raw = research.routes[batch];
  for (const [i, n] of scope.items.entries()) {
    const node = raw.items[i];
    assert.equal(n.entryId, node.entryId);
    const { frames } = lookup(n),
      src = original(node).frames;
    assert.equal(frames.length, src.length);
    if (!frames.length) {
      assert.equal(n.status, "待补");
      missing++;
      continue;
    }
    assert.equal(frames[0].state, n.stateId);
    total++;
    frames.forEach((f, j) => {
      assert.equal(f.state, src[j].state);
      add(f.id, src[j].id, batch);
    });
  }
  scope.global.forEach((x, i) => add(x.frame, raw.global[i].frame, batch));
}
assert.equal(total, 350);
assert.equal(missing, 4);
safe.online = true;
const json = JSON.stringify(safe).replaceAll("<", "\\u003c");
assert(
  !/竞品知识库|\/Users\/|github.com|\.png|\/r07\/|[a-f0-9]{64}/.test(json),
);
writeFileSync(
  dest + "/index.html",
  html
    .replace(payload(html), () => json)
    .replace("<head>", '<head><link rel="icon" href="data:,">')
    .replace("工作台 · 分享版", "工作台 · 页面截图"),
);
// Standalone report only. Never attach the research payload or preview manifest.
const report = readFileSync("output/汇报版.html", "utf8");
assert(report.includes('id="brief"') && !report.includes('id="data"'));
assert(
  !/竞品知识库|\/Users\/|\/r07\/|data:image|\.(png|webp|jpg)|<img\b|[a-f0-9]{64}/i.test(
    report,
  ),
);
writeFileSync(dest + "/report.html", report);
for (const key of ["r03", "r06", "r04"])
  copyFileSync(
    "output/全量页面架构-" + key + ".svg",
    dest + "/map-" + key + ".svg",
  );
for (const key of ["r03", "r06", "r04"])
  copyFileSync(
    "output/页面层级-" + key + ".svg",
    dest + "/pages-" + key + ".svg",
  );
copyFileSync("output/页面主表.csv", dest + "/pages.csv");
writeFileSync(dest + "/.nojekyll", "");
copyFileSync("output/可转发·去敏工作台.html", dest + "/share.html");
copyFileSync("output/鸿蒙智行·去敏分享包.zip", dest + "/atlas-safe.zip");
console.error({
  total,
  missing,
  frames: Object.keys(safe.media).length,
  masked: Object.values(safe.media).filter((x) => x[2]).length,
});
console.log(dest);
