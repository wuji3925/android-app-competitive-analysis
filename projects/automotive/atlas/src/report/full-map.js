// A single projection for the browser, the one-column mobile view and the SVG.
// Every row is emitted exactly once; a shared destination can have several ports.
const colors = [
  ["#6943ae", "#f2eefd", "#d9cbf1"],
  ["#a54e15", "#fff2e6", "#f1d3ba"],
  ["#1955c8", "#eaf1ff", "#bfd2fc"],
  ["#006f66", "#e4f6f1", "#b6e4dc"],
  ["#374f86", "#eef2fc", "#cdd8ed"],
];
const escape = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const length = (s) =>
  Array.from(s).reduce((sum, c) => sum + (c.charCodeAt(0) > 255 ? 1 : 0.62), 0);
const rect = (x, y, w, h, fill, stroke = "none", r = 8, extra = "") =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${stroke}" ${extra}/>`;
const txt = (
  x,
  y,
  t,
  size = 16,
  ink = "#19304d",
  weight = 500,
  anchor = "start",
) =>
  `<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" fill="${ink}" text-anchor="${anchor}">${escape(t)}</text>`;
const line = (d, c, w = 1.5, attrs = "") =>
  `<path d="${d}" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" fill="none" ${attrs}/>`;
function group(n, content, type = "item") {
  return `<g data-entry="${escape(n.entryId)}" data-label="${escape(n.label)}" data-page="${escape(n.pageId || "")}" class="${type}" tabindex="0" role="button" aria-label="${escape(n.label + " · " + n.kind)}"><title>${escape((n.path || n.label) + " · " + n.reason + (n.trigger ? " · 入口「" + n.trigger + "」" : ""))}</title>${content}</g>`;
}
export function fullMap(batch, slot = null) {
  const rows = batch.rows.filter((n) => slot == null || n.slot === slot);
  const roots = rows.filter((n) => n.root).sort((a, b) => a.slot - b.slot);
  const children = new Map(),
    byId = new Map(rows.map((n) => [n.entryId, n]));
  const unlinked = rows.filter((n) => !n.root && !n.parentId);
  const seen = new Set(),
    edges = [],
    nodes = [];
  for (const n of rows)
    if (n.parentId) {
      if (!n.source || !byId.has(n.parentId) || !n.events.length)
        throw Error("Missing edge evidence " + n.entryId);
      if (!children.has(n.parentId)) children.set(n.parentId, []);
      children.get(n.parentId).push(n);
    }
  const pending = rows.filter((n) => !n.traced && !n.root);
  const col = 280,
    W = col * roots.length + 20,
    mid = W / 2,
    base = 90;
  const left = (i) => 20 + i * col;
  function mark(n) {
    if (seen.has(n.entryId)) throw Error("Duplicate entry " + n.entryId);
    seen.add(n.entryId);
  }
  const homeY = base + 70;
  const owner = rows[0].batch === "r06";
  const homeH = owner ? 112 : 82;
  const homeEnd = homeY + homeH;
  const join = rows.filter(
    (n) =>
      n.traced &&
      n.page &&
      n.label === "预约试驾" &&
      byId.get(n.parentId)?.root,
  );
  const pair =
    join.length === 2 &&
    join[0].pageId === join[1].pageId &&
    join[0].slot === 2 &&
    join[1].slot === 3
      ? join.sort((a, b) => a.slot - b.slot)
      : null;
  const thin = "#94a8c7";
  function arrow(a, n, d, color, x, y, down = false) {
    edges.push(
      line(
        d,
        color,
        1.45,
        `data-source="${a.entryId}" data-target="${n.entryId}"`,
      ),
    );
    edges.push(
      `<path d="${down ? `M${x - 4} ${y - 7}h8l-4 7Z` : `M${x - 6} ${y - 3.6}v7.2l6 -3.6Z`}" fill="${color}"/>`,
    );
  }
  if (slot === null) {
    nodes.push(
      txt(22, 32, "鸿蒙智行  /  页面信息架构", 21, "#1c3356", 660),
      txt(
        W - 22,
        31,
        "Android 3.0.4.260   ·   " +
          batch.name +
          "   ·   " +
          rows.length +
          " 项",
        16,
        "#506583",
        500,
        "end",
      ),
      txt(
        22,
        62,
        "数字表示页面层级    ─  目录分组    →  实录操作    页内切换与浮层不增加页级",
        15,
        "#506583",
      ),
    );
  } else {
    nodes.push(
      txt(
        mid,
        28,
        roots[0].label + " · " + batch.name,
        17,
        "#243e67",
        640,
        "middle",
      ),
      txt(mid, 54, "数字为页级 · 箭头为实录", 14, "#506583", 500, "middle"),
    );
  }
  nodes.push(
    rect(mid - 102, base - 14, 204, 44, "#172f55", "none", 12),
    txt(mid, base + 15, "鸿蒙智行 App", 20, "white", 650, "middle"),
  );
  if (pair) {
    const cx = left(3) - 10,
      y = homeEnd + 26;
    nodes.push(
      rect(cx - 166, y, 332, 48, "#2059c8", "none", 11),
      txt(cx, y + 30, "预约试驾", 18, "white", 650, "middle"),
    );
    pair.forEach((n, i) => {
      mark(n);
      const x = cx + (i ? 111 : -111),
        ox = cx + (i ? 85 : -85);
      arrow(
        byId.get(n.parentId),
        n,
        `M${ox} ${homeEnd} V${homeEnd + 9} H${x} V${y - 4}`,
        "#2059c8",
        x,
        y,
        true,
      );
      nodes.push(
        group(
          n,
          rect(x - 43, y + 9, 86, 30, "#3a70d6", "none", 6) +
            txt(x, y + 29, n.tab + "入口", 14, "#fff", 570, "middle"),
          "sharedPort",
        ),
      );
    });
    nodes.push(
      `<g role="button" tabindex="0" class="joinCase" data-case="drive" aria-label="预约试驾双入口">${rect(cx - 64, y, 128, 48, "transparent")}</g>`,
    );
  }
  // One orthogonal tree per tab. A rootless item has no incoming line, even
  // if its own downstream interactions have been observed.
  function branch(n, x, right, y, level, orig, partial = false) {
    mark(n);
    const [ink, pale, border] = colors[n.slot];
    const state = n.kind === "浮层" || n.kind === "页内";
    const tier = level + (n.page ? 1 : 0);
    const tag = state
      ? n.kind
      : partial
        ? n.parentId
          ? "中段"
          : "缺源"
        : String(tier);
    const chip = tag.length > 1 ? 38 : 24;
    const dup =
      n.parentId &&
      children.get(n.parentId).some((t) => t !== n && t.label === n.label);
    const subtitle =
      dup && n.trigger
        ? "入口 · " + n.trigger
        : n.kind === "网页"
          ? "网页"
          : null;
    const height = subtitle ? 56 : 36;
    const width = right - x,
      titleSize = Math.min(
        17,
        Math.floor((width - chip - 25) / Math.max(1, length(n.label))),
      );
    const shade = state
      ? "#fff7e8"
      : partial
        ? "#fffdf9"
        : tier === 2
          ? pale
          : "#fff";
    const accent = state || partial ? "#915308" : ink;
    const c = state || partial ? "#dfb678" : border;
    const mainY = y + (subtitle ? 23 : 24);
    if (orig) {
      const stem = x - 13,
        yy = y + height / 2;
      const trunk =
        pair && n.slot === 3 && orig === homeEnd
          ? `M${stem + 170} ${orig}V${orig + 82}H${stem}`
          : `M${stem} ${orig}`;
      arrow(
        byId.get(n.parentId),
        n,
        `${trunk}V${yy}H${x - 4}`,
        partial ? "#a66b22" : ink,
        x,
        yy,
      );
    }
    nodes.push(
      group(
        n,
        rect(
          x,
          y,
          width,
          height,
          shade,
          c,
          8,
          state || partial ? 'stroke-dasharray="4 3"' : "",
        ) +
          rect(
            x + 7,
            y + 7,
            chip,
            22,
            state || partial ? "#fbeacc" : tier === 2 ? ink : pale,
            "none",
            5,
          ) +
          txt(
            x + 7 + chip / 2,
            y + 23,
            tag,
            13,
            tier === 2 && !partial && !state ? "#fff" : accent,
            640,
            "middle",
          ) +
          txt(
            x + chip + 15,
            mainY,
            n.label,
            titleSize,
            "#19304d",
            tier === 2 ? 620 : 510,
          ) +
          (subtitle
            ? txt(
                x + chip + 15,
                y + 44,
                subtitle,
                Math.min(
                  14,
                  Math.floor((width - chip - 23) / length(subtitle)),
                ),
                "#506681",
              )
            : ""),
      ),
    );
    let next = y + height + 7;
    for (const child of children.get(n.entryId) || [])
      next = branch(child, x + 18, right, next, tier, y + height, partial);
    return next;
  }
  let end = homeEnd + 8;
  roots.forEach((root, i) => {
    mark(root);
    const x = left(i),
      center = x + 130,
      [ink, pale, border] = colors[root.slot];
    const items = children.get(root.entryId) || [];
    const home = batch.homes[root.slot];
    const count = rows.filter((n) => n.slot === root.slot).length;

    edges.push(
      line(
        `M${mid} ${base + 30}V${base + 48}H${center}V${homeY}`,
        thin,
        1.8,
        `data-root="${root.entryId}"`,
      ),
    );
    nodes.push(
      group(
        root,
        rect(x, homeY, 260, homeH, pale, border, 12) +
          rect(x + 12, homeY + 13, 30, 28, ink, "none", 7) +
          txt(x + 27, homeY + 33, "1", 16, "white", 660, "middle") +
          txt(x + 52, homeY + 35, root.label, 24, ink, 680) +
          txt(
            x + 246,
            homeY + 33,
            root.seen ? items.length + " 个直接入口" : "首页未采到",
            14,
            ink,
            540,
            "end",
          ) +
          txt(
            x + 14,
            homeY + 64,
            home?.duty || "只保留底部位置",
            16,
            "#334d6e",
          ) +
          (owner
            ? txt(
                x + 14,
                homeY + 94,
                home.words.join(" · "),
                Math.min(15, Math.floor(234 / length(home.words.join(" · ")))),
                "#50627a",
              )
            : ""),
        "treeTab ink" + root.slot,
      ),
    );
    let y =
      homeEnd + (pair && pair.some((n) => n.slot === root.slot) ? 90 : 20);
    for (const child of items) {
      if (!pair?.includes(child))
        y = branch(child, x + 18, x + 260, y, 1, homeEnd);
    }
    if (!items.length) {
      nodes.push(
        txt(
          x + 130,
          y + 14,
          home ? "尚无直达实录" : "缺首页稳定帧",
          15,
          "#6b7890",
          500,
          "middle",
        ),
      );
      y += 36;
    }
    if (
      !pending.length ||
      !rows.some((n) => n.slot === root.slot && !n.traced && !n.root)
    )
      nodes.push(
        txt(
          x + 130,
          y + 17,
          "已列 " + count + " 项 · 含首页",
          14,
          "#607390",
          500,
          "middle",
        ),
      );
    end = Math.max(end, y + 40);
  });
  if (unlinked.length) {
    const start = end + 5;
    nodes.push(
      rect(10, start, W - 20, slot == null ? 56 : 72, "#fff4df", "none", 10),
    );
    const desc = "来源未确认及仅录中段 · " + pending.length + " 项";
    nodes.push(
      txt(23, start + 28, desc, slot == null ? 18 : 16, "#865722", 620),
    );
    nodes.push(
      txt(
        slot == null ? 327 : 23,
        start + (slot == null ? 28 : 54),
        slot == null
          ? "下方按核查方向排列，不认定为对应首页的子页。仅有操作前后帧的中段保留箭头。"
          : "按核查方向排放，未确认首页归属。",
        slot == null ? 15 : 13,
        "#865722",
      ),
    );
    roots.forEach((root, i) => {
      const group = unlinked.filter((n) => n.slot === root.slot);
      if (!group.length) return;
      const x = left(i);
      let y = start + (slot == null ? 70 : 84);
      nodes.push(
        txt(x + 4, y + 16, "核查方向 · " + root.label, 16, "#75512d", 610),
      );
      y += 30;
      for (const n of group) y = branch(n, x, x + 260, y, 0, null, true);
      end = Math.max(end, y + 12);
    });
  }
  if (slot == null && batch.extra.length) {
    const global = batch.extra.filter(([, name]) => name.includes("五栏之外"));
    if (global.length)
      nodes.push(
        txt(
          25,
          end + 18,
          global.map(([, name]) => name).join("、"),
          16,
          "#77531a",
        ),
      );
    if (global.length) end += 36;
  }
  if (seen.size !== rows.length || rows.some((n) => !seen.has(n.entryId)))
    throw Error("Incomplete " + batch.name);
  const H = end + 16;
  return {
    width: W,
    height: H,
    svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="PingFang SC,Microsoft YaHei,sans-serif" aria-label="鸿蒙智行页面架构 · ${escape(batch.name)}"><title>鸿蒙智行 · ${escape(batch.name)} · 全部 ${rows.length} 个目录项</title>${rect(0, 0, W, H, "#fff")}${edges.join("")}${nodes.join("")}</svg>`,
  };
}
