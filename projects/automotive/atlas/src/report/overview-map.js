import { businessForest } from "./business.js";
// One occurrence per path. Preserve the reading order when a wide branch spans columns.
const colors = [
  "#6248ad",
  "#a45415",
  "#225cc8",
  "#007666",
  "#315379",
  "#126a95",
  "#865137",
  "#564c99",
  "#a44468",
  "#3b5776",
];
export const statusColor = (s) =>
  s === "已验证"
    ? "#008670"
    : s === "未覆盖"
      ? "#98a6ba"
      : s === "入口可见" || s === "部分验证"
        ? "#3675d2"
        : "#c6791e";
export function makeForest(m, features, business = false) {
  const nodes = [],
    roots = [],
    detached = [];
  function add(parent, title, data = {}) {
    const node = {
      key: nodes.length,
      title,
      parent: parent?.key,
      depth: parent ? parent.depth + 1 : 1,
      children: [],
      ...data,
    };
    nodes.push(node);
    parent?.children.push(node);
    return node;
  }
  if (business) {
    businessForest(m, add, roots);
    return { nodes, roots, detached, kind: "business" };
  }
  if (features) {
    features.domains.forEach((d, i) => {
      const domain = add(null, d.name, { slot: i });
      roots.push(domain);
      for (const a of features.modules.filter((t) => t.parent === d.id)) {
        const mod = add(domain, a.name, { module: a.id });
        for (const f of features.items.filter((t) => t.parent === a.id))
          add(mod, f.name, { feature: f.id, status: f.status });
      }
    });
  } else {
    const byId = new Map(m.pages.map((p) => [p.id, p]));
    function page(parent, p, slot) {
      const n = add(parent, p.root && parent ? "车险 · " + p.title : p.title, {
        pid: p.id,
        slot,
      });
      function rows(owner, items, showAreas) {
        const sections = new Set();
        for (const r of items) {
          if (
            showAreas &&
            r.area !== "顶部工具" &&
            !sections.has(r.area) &&
            r.items.some((t) => !t.target)
          ) {
            sections.add(r.area);
            const same = items.filter((v) => v.area === r.area);
            // Keep meaningful on-screen groups and the controls attached to them.
            const compact = [
              "品牌专区",
              "热门活动",
              "热门话题",
              "视频图集",
              "页内分栏",
              "车型筛选",
              "动态筛选",
              "动态内容",
              "推荐内容",
              "双12",
              "今日上新",
              "V8专属",
              "品牌",
              "享界车系",
              "问界车系",
              "车辆功能",
              "快捷控制",
              "车况与记录",
              "设置与支持",
              "账户与记录",
              "试驾与用车",
              "个人资料",
            ];
            if (compact.includes(r.area)) {
              const group = add(owner, r.area, {
                topic: true,
                slot,
                rows: same,
                area: true,
              });
              if (r.area === "页内分栏")
                for (const item of r.items)
                  add(group, item.label, {
                    topic: true,
                    slot,
                    rows: same,
                    area: true,
                  });
              if (r.area === "热门活动")
                add(group, "活动卡片 · 立即报名", {
                  topic: true,
                  slot,
                  rows: same,
                  area: true,
                });
            }
          }
          let plain = [];
          const flush = () => {
            if (plain.length)
              add(owner, plain.join(" · "), {
                topic: true,
                slot,
                area: true,
                rows: [r],
              });
            plain = [];
          };
          for (const item of r.items) {
            if (item.target) {
              flush();
              page(owner, byId.get(item.target), slot);
            } else if (
              showAreas &&
              r.area !== "顶部工具" &&
              !owner.children.some(
                (c) => c.rows?.includes(r) && c.title === r.area,
              )
            ) {
              if (plain.join(" · ").length + item.label.length > 10) flush();
              plain.push(item.label);
            }
          }
          flush();
        }
      }
      if (p.root && p.slot === 0) {
        for (const c of m.channels) {
          const channel = add(n, c.label, { channel: c.id });
          if (c.gap) add(channel, "未采到内容", { gap: true });
          else rows(channel, c.rows, true);
          if (c.lead)
            add(channel, "线下活动 · 位置待核", {
              lead: true,
              gap: true,
              topic: true,
              slot: 0,
              rows: [],
              reason: c.lead.gap,
            });
        }
      } else if (p.order.length) {
        rows(n, p.order, (!parent && p.root) || p.title === "我的活动");
      } else for (const id of p.children) page(n, byId.get(id), slot);
      return n;
    }
    m.tabNames.forEach((name, i) => {
      const p = m.pages.find((p) => p.root && p.slot === i);
      const n = p ? page(null, p, i) : add(null, name, { slot: i, gap: true });
      n.title = name;
      if (!p) add(n, "首页待补", { gap: true });
      roots.push(n);
    });
    for (const p of m.pages.filter((p) => !p.level && !p.parent)) {
      const n = page(null, p, null);
      detached.push(n);
    }
  }
  return { nodes, roots, detached, kind: features ? "features" : m.batch };
}
// Split only between complete sibling branches. Minimise variance without reordering.
function columns(list, k, weight) {
  if (k <= 1 || list.length < 2) return [list];
  const total = list.reduce((s, n) => s + weight(n), 0);
  let best = Infinity,
    idx = 1,
    left = 0;
  for (let i = 1; i <= list.length - Math.min(k, list.length) + 1; i++) {
    left += weight(list[i - 1]);
    if (Math.abs(left - total / k) < best) {
      best = Math.abs(left - total / k);
      idx = i;
    }
  }
  return [list.slice(0, idx), ...columns(list.slice(idx), k - 1, weight)];
}
export function layoutForest(forest, fold, ratio) {
  const { roots, kind, detached } = forest;
  const isFeature = kind === "features";
  const portrait = ratio > 1;
  const width =
      kind === "business"
        ? portrait
          ? 716
          : 1470
        : portrait
          ? isFeature
            ? 760
            : 678
          : 1710,
    rects = [],
    edges = [],
    bands = [],
    labels = [];
  const heightOf = (n) =>
    fold.has(n.key) ? 1 : n.children.reduce((s, t) => s + heightOf(t), 1);
  const spans = roots.map((r, i) =>
    kind === "r03" && i > 2 && !fold.has(r.key) ? 3 : 1,
  );
  const unit = (width - 20) / spans.reduce((a, b) => a + b, 0);
  let start = 10,
    max = 0;
  const groups = roots.map((root, i) => {
    const w = unit * spans[i],
      x = start;
    start += w;
    const parts = columns(
      fold.has(root.key) ? [] : root.children,
      spans[i],
      heightOf,
    );
    for (const col of parts)
      max = Math.max(
        max,
        col.reduce((s, t) => s + heightOf(t), 0),
      );
    return { x, w, root, parts, color: colors[i] };
  });
  const orphanCols = portrait ? 4 : 10;
  const pending = columns(fold.has(-1) ? [] : detached, orphanCols, heightOf);
  const extra = detached.length
    ? Math.max(
        ...pending.map((col) => col.reduce((s, t) => s + heightOf(t), 0)),
      )
    : 0;
  const rows = max + extra;
  const lanes =
    kind === "r03"
      ? [roots.slice(0, 3), [roots[3]], [roots[4]]]
      : isFeature
        ? [
            roots.slice(0, 2),
            roots.slice(2, 5),
            roots.slice(5, 7),
            roots.slice(7),
          ]
        : [[roots[0]], roots.slice(1, 3), roots.slice(3)];
  const laneDepth = (lane) => lane.reduce((s, r) => s + heightOf(r) - 1, 0);
  const compactRows = Math.max(...lanes.map(laneDepth));
  const row = portrait
    ? Math.max(
        15,
        Math.min(
          kind === "business" ? 39 : 26,
          (width * ratio - 220) / (compactRows + extra || 1),
        ),
      )
    : Math.max(
        19,
        Math.min(
          kind === "business" ? 47 : 34,
          (width * ratio - (detached.length ? 184 : 126)) / Math.max(1, rows),
        ),
      );
  const mid = width / 2;
  function line(d, color, weight = 1.5, dashed = false) {
    edges.push({ d, color, weight, dashed });
  }
  function card(n, x, y, w, h, color, role) {
    rects.push({ n, x, y, w, h, color, role });
  }
  function tree(parent, n, x, y, end, color, level = 0) {
    const h = row - (kind === "business" ? 4 : 2),
      w = end - x;
    if (parent)
      line(
        `M${parent.x} ${parent.y} V${y + h / 2 - 4} q0 4 4 4 h${x - parent.x - 4}`,
        n.lead ? "#ae791c" : color + "88",
        1.5,
        !!n.lead || !!n.unlinked,
      );
    card(n, x, y, w, h, color, "node");
    y += row;
    if (!fold.has(n.key)) {
      const port = { x: x + 7, y: y - 4 };
      for (const t of n.children)
        y = tree(port, t, x + (level >= 3 ? 11 : 15), y, end, color, level + 1);
    }
    return y;
  }
  const headingY = 66;
  let lower = 128 + max * row;
  if (portrait) {
    lower = 0;
    const w = (width - 14) / lanes.length;
    lanes.forEach((lane, i) => {
      let y = 64;
      const x = 7 + i * w;
      line(`M${mid} 42 V51 H${x + 3} V77`, "#9eafc6");
      for (const root of lane) {
        const color = colors[root.slot];
        line(`M${x + 3} 52 V${y + 14} H${x + 11}`, color + "77");
        card(root, x + 10, y, w - 15, 29, color, "root");
        y += 33;
        if (!fold.has(root.key)) {
          const port = { x: x + 17, y: y - 5 };
          bands.push({
            x: x + 10,
            y: y - 1,
            w: w - 15,
            h: (heightOf(root) - 1) * row + 2,
            color,
          });
          for (const n of root.children)
            y = tree(port, n, x + 26, y, x + w - 5, color);
        }
        y += 9;
      }
      lower = Math.max(lower, y);
    });
  } else
    for (const g of groups) {
      const { root, x, w, parts, color } = g,
        cx = x + w / 2;
      line(`M${mid} 42 V52 H${cx} V${headingY}`, color + "88", 1.8);
      card(root, x + 5, headingY, w - 10, 36, color, "root");
      const partW = w / parts.length;
      parts.forEach((col, j) => {
        let y = 115;
        let left = x + partW * j;
        if (col.length) {
          bands.push({
            x: left + 4,
            y: 108,
            w: partW - 8,
            h: col.reduce((s, n) => s + heightOf(n), 0) * row + 10,
            color,
          });
          for (const n of col)
            y = tree(
              { x: left + 11, y: 100 },
              n,
              left + 22,
              y,
              left + partW - 6,
              color,
            );
        }
      });
    }
  if (detached.length) {
    const top = lower;
    labels.push({
      x: 18,
      y: top + 23,
      text:
        "归属待核   ·   " +
        forest.nodes.filter((n) => n.slot === null && n.pid).length +
        " 页    缺首页路径，局部关系单列",
    });
    pending.forEach((col, i) => {
      let y = top + 36,
        x = 14 + (i * (width - 20)) / orphanCols;
      for (const n of col)
        y = tree(null, n, x, y, x + (width - 20) / orphanCols - 8, "#90602e");
    });
  }
  const total = detached.length ? 184 : 126;
  return {
    width,
    height: portrait
      ? lower + (detached.length ? 52 + extra * row : 0)
      : total + rows * row,
    edges,
    rects,
    bands,
    labels,
  };
}
