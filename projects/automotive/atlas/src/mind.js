import { palette } from "./routes.js";
import { esc } from "./model.js";

// The same occurrence tree drives the live mind map and the complete vector export.
// "Pending" is a visual filing group only. It never receives an entry or page ID.
export function mindTree(m, options = {}) {
  const { complete = false, folded = [], extra = [], offsets = {} } = options;
  const trail = m.trailList || [],
    selected = m.current;
  const home = !complete && !selected;
  const root = {
    id: "app",
    name: "鸿蒙智行",
    sub: "Android · " + m.scope.batch,
    style: "app",
    children: [],
    color: "#2859c8",
  };
  const isPending = (n) => n.status === "归属待核" || n.status === "人工待核";
  function item(n, tab = false) {
    const kids = m.children(n),
      s = tab ? m.stats(n) : null;
    return {
      id: n.entryId,
      entry: n,
      name: n.label,
      style: tab ? "tab" : "leaf",
      slot: n.slot,
      color: palette[n.slot],
      kind: n.kind,
      children: [],
      active: trail.includes(n),
      count: kids.length,
      link: tab ? "directory" : isPending(n) ? "pending" : "observed",
      sub: tab
        ? n.stateId
          ? "首页 · " + s.direct + " 个实录入口"
          : "首页待补"
        : isPending(n)
          ? home && n.stateId
            ? n.kind + " · " + n.stateId + " · 待核"
            : n.status + " · 缺前后帧"
          : home && n.steps.length > 1
            ? (n.trigger !== n.label && n.trigger.length <= 6
                ? n.trigger
                : "实录") +
              " · " +
              n.steps.length +
              " 步"
            : [
                n.kind === "页面" ? "" : n.kind,
                n.trigger !== n.label ? n.trigger : "",
                ...n.steps,
              ]
                .filter(Boolean)
                .join(" · "),
    };
  }
  function group(r) {
    const waiting = m.pending(r);
    return {
      id: "pending-" + r.entryId,
      slot: r.slot,
      color: palette[r.slot],
      style: "folder",
      link: "pending",
      name: "归属待核",
      sub: "缺少连续前后帧",
      count: waiting.length,
      children: [],
      root: r,
    };
  }
  function more(r, n) {
    return {
      id: "more-" + r.entryId,
      slot: r.slot,
      color: palette[r.slot],
      style: "more",
      link: "directory",
      root: r,
      name: "全部入口",
      count: n,
      children: [],
    };
  }
  // Overview is deliberately shallow. All its leaf nodes are siblings, even when stacked.
  if (home) {
    root.children = m.roots.map((r) => {
      const x = item(r, true),
        kids = m.children(r),
        waiting = m.pending(r);
      const sample = [...kids, ...waiting].slice(0, options.limit ?? 4);
      x.children = sample.map((n) => item(n));
      if (kids.length + waiting.length > sample.length)
        x.children.push(more(r, kids.length + waiting.length));
      return x;
    });
    return root;
  }
  const automatic = new Set(trail.map((t) => t.entryId));
  if (selected && trail[0].status === "归属待核")
    automatic.add("pending-" + m.roots[m.tab].entryId);
  const open = (k) =>
    complete ||
    (!folded.includes(k) && (automatic.has(k) || extra.includes(k)));
  function connect(parent, choices) {
    // Window long sibling lists without dropping any entry from the directory, search or full export.
    const size = options.limit ?? 7,
      focus = choices.findIndex((x) => trail.includes(x.entry));
    const start = complete
      ? 0
      : Math.min(
          Math.floor((choices.length - 1) / size) * size,
          offsets[parent.id] ?? Math.floor(Math.max(0, focus) / size) * size,
        );
    const slice = complete
      ? choices
      : choices.slice(Math.max(0, start), Math.max(0, start) + size);
    parent.children = slice;
    for (const child of slice) {
      if (child.style === "folder") {
        child.expandable = true;
        if (open(child.id))
          connect(
            child,
            m.pending(child.root).map((n) => item(n)),
          );
      } else if (child.entry) {
        const kids = m.children(child.entry).map((n) => item(n));
        child.expandable = !!kids.length;
        if (kids.length && open(child.id)) connect(child, kids);
      }
    }
    if (!complete && choices.length > size) {
      const page = (title, offset) => ({
        id: "pager-" + parent.id + "-" + offset,
        style: "more",
        color: parent.color,
        slot: parent.slot,
        link: "directory",
        name: title,
        offset,
        owner: parent.id,
        children: [],
      });
      if (start > 0) slice.unshift(page("上一组", start - size));
      if (start + size < choices.length)
        slice.push(
          page(
            "下一组 · 还有 " + (choices.length - start - size) + " 项",
            start + size,
          ),
        );
    }
  }
  const tabs = complete ? m.roots : [m.roots[m.tab]];
  for (const r of tabs) {
    const t = item(r, true);
    const kids = m.children(r).map((n) => item(n));
    const pending = m.pending(r);
    if (pending.length) {
      const g = group(r);
      if (!complete && (!kids.length || trail[0]?.status === "归属待核"))
        automatic.add(g.id);
      if (!complete && trail[0]?.status === "归属待核") kids.unshift(g);
      else kids.push(g);
    }
    if (!folded.includes(t.id) || complete) connect(t, kids);
    t.expandable = !!kids.length;
    root.children.push(t);
  }
  return complete ? root : root.children[0];
}

// Compute fixed slot order instead of letting the graph library reorder bottom tabs.
export function branchLayout(top, vertical = false, compact = false) {
  const nodes = [],
    edges = [];
  const column = vertical ? 244 : 275;
  let cursor = 0;
  function visit(t, depth) {
    const w = t.style === "app" ? 184 : t.style === "tab" ? 215 : 209,
      h = t.style === "more" ? (compact ? 34 : 44) : compact ? 64 : 72;
    const node = { ...t, width: w, height: h };
    nodes.push(node);
    const axis = depth * column;
    const peers = t.children.map((c) => {
      edges.push([t.id, c.id, c.link, c.color, c.active]);
      return visit(c, depth + 1);
    });
    const span = vertical ? w : h;
    let mid;
    if (peers.length) mid = (peers[0] + peers.at(-1)) / 2;
    else {
      mid = cursor + span / 2;
      cursor += span + (vertical ? 26 : compact ? 6 : 15);
    }
    node.position = vertical
      ? { x: mid - w / 2, y: depth * 141 }
      : { x: axis, y: mid - h / 2 };
    return mid;
  }
  visit(top, 0);
  return { nodes, edges };
}
// Reserve a native-size row for each tab. Short screens show fewer example
// entries, while the directory, branch view and SVG retain the complete tree.
export function overviewLayout(root, width = 1210, height = 650) {
  const gap = 12;
  const w = Math.max(
    165,
    Math.min(232, Math.floor((width - 32 - 4 * gap) / 5)),
  );
  const short = height < 550;
  const top = short ? 90 : 116;
  const start = top + (short ? 110 : 118);
  const nodes = [
      {
        ...root,
        position: { x: 2 * (w + gap) + (w - 178) / 2, y: 0 },
        width: 178,
        height: short ? 60 : 70,
      },
    ],
    edges = [];
  root.children.forEach((r, i) => {
    const x = i * (w + gap);
    nodes.push({ ...r, position: { x, y: top }, width: w, height: 94 });
    edges.push([root.id, r.id, "directory", r.color]);
    const inset = w >= 207 ? 26 : 19;
    r.children.forEach((t, k) => {
      nodes.push({
        ...t,
        compact: true,
        position: { x: x + inset, y: start + k * 66 },
        width: w - inset,
        height: t.style === "more" ? 40 : 57,
      });
      edges.push([r.id, t.id, t.link, t.color, false, "rail"]);
    });
  });
  return { nodes, edges };
}
export function mindSvg(model) {
  const { nodes, edges } = branchLayout(mindTree(model, { complete: true }));
  const byId = new Map(nodes.map((t) => [t.id, t]));
  const w = Math.max(...nodes.map((n) => n.position.x + n.width)) + 88,
    h = Math.max(...nodes.map((n) => n.position.y + n.height)) + 187;
  const text = (x, y, s, sz = 15, fill = "#1c3555", bold = 500) =>
    `<text x="${x}" y="${y}" font-size="${sz}" fill="${fill}" font-weight="${bold}">${esc(s)}</text>`;
  const links = edges
    .map(([from, to, type, color]) => {
      const a = byId.get(from),
        b = byId.get(to),
        x = a.position.x + a.width,
        y = a.position.y + a.height / 2,
        xx = b.position.x,
        yy = b.position.y + b.height / 2;
      const mid = (x + xx) / 2;
      return `<path d="M${x} ${y} C${mid} ${y} ${mid} ${yy} ${xx} ${yy}" stroke="${color}" stroke-width="1.8" fill="none" opacity=".72" ${type === "pending" ? 'stroke-dasharray="5 5"' : ""}/>${type === "observed" ? `<path d="M${xx - 9} ${yy - 5}l9 5-9 5" fill="${color}"/>` : ""}`;
    })
    .join("");
  const boxes = nodes
    .map((n) => {
      const app = n.style === "app",
        pen = app ? "white" : n.color;
      return `<g transform="translate(${n.position.x},${n.position.y})"><rect width="${n.width}" height="${n.height}" fill="${app ? n.color : "white"}" rx="12" stroke="${n.color}" stroke-opacity=".65" ${n.link === "pending" ? 'stroke-dasharray="5 4"' : ""}/>${text(14, 29, n.name, n.name.length > 11 ? 12 : 15, pen, 650)}${text(14, 52, n.sub, n.sub.length > 15 ? 10 : 12, app ? "white" : "#526680")}</g>`;
    })
    .join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" font-family="PingFang SC,Microsoft YaHei,sans-serif"><rect width="100%" height="100%" fill="#f4f7fc"/>${text(44, 55, "鸿蒙智行   /   页面架构思维导图", 32, "#182f53", 650)}${text(44, 96, "Android 3.0.4.260     " + model.scope.role + "     " + model.scope.batch + "       ─  目录归属      →  有操作记录      ┄  待核，缺前后帧      ·      系统返回见工作台详情", 18)}<g transform="translate(44 145)">${links}${boxes}</g></svg>`;
}
