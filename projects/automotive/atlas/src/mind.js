import { palette } from "./routes.js";
import { esc } from "./model.js";

// The same occurrence tree drives the live mind map and the complete vector export.
// "Pending" is a visual filing group only. It never receives an entry or page ID.
export function mindTree(m, options = {}) {
  const { complete = false } = options;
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
  // The live branch and the complete export visit exactly the same entries.
  // Selection only highlights a path. It never changes the shape of this tree.
  function expand(entry, tab = false) {
    const node = item(entry, tab);
    node.children = m.children(entry).map((child) => expand(child));
    if (tab && m.pending(entry).length) {
      const pending = group(entry);
      pending.children = m.pending(entry).map((child) => expand(child));
      node.children.push(pending);
    }
    return node;
  }
  if (!complete) return expand(m.roots[m.tab], true);
  root.children = m.roots.map((r) => expand(r, true));
  return root;
}

// Wrap large runs of sibling leaves onto parallel rails. Each node is still
// connected directly to its real parent, with no synthetic intermediate pages.
export function spreadLayout(top, wide = true) {
  // Keep the five tabs in app order. On wide screens each subtree has its
  // own horizontal space, avoiding a single very tall strip of entries.
  if (top.style === "app" && wide) {
    const hub = { ...top, width: 210, height: 64, down: true };
    const nodes = [hub],
      edges = [];
    let x = 0;
    for (const tab of top.children) {
      const branch = spreadLayout(tab);
      let width = 0;
      for (const n of branch.nodes) {
        width = Math.max(width, n.position.x + n.width);
        n.position.x += x;
        n.position.y += 140;
        if (n.style === "tab") n.up = true;
        nodes.push(n);
      }
      edges.push([
        hub.id,
        tab.id,
        "directory",
        tab.color,
        tab.active,
        { header: true },
      ]);
      for (const edge of branch.edges) {
        if (edge[5]) edge[5].top += 140;
        edges.push(edge);
      }
      x += width + 94;
    }
    hub.position = { x: (x - 94 - hub.width) / 2, y: 0 };
    return { nodes, edges };
  }
  const nodes = [],
    edges = [];
  const pitch = 260,
    step = 78;
  let cursor = 0;
  function place(t, depth) {
    const width = t.style === "tab" ? 218 : 210,
      height = 64;
    const x = depth * pitch;
    const node = { ...t, width, height };
    nodes.push(node);
    const children = t.children;
    const leaves = children.filter((c) => !c.children.length);
    const wrap = t.style === "folder" && leaves.length > 7;
    const points = [];
    for (const c of children) {
      if (wrap && !c.children.length) continue;
      edges.push([t.id, c.id, c.link, c.color, c.active]);
      points.push(place(c, depth + 1));
    }
    if (wrap) {
      const columns = Math.ceil(Math.sqrt(leaves.length / 3));
      const rows = Math.ceil(leaves.length / columns);
      const top = cursor + 28;
      const mid = top + ((rows - 1) * step) / 2 + height / 2;
      leaves.forEach((child, i) => {
        const col = Math.floor(i / rows);
        const y = top + (i % rows) * step;
        nodes.push({
          ...child,
          width: 210,
          height,
          position: { x: x + (col + 1) * pitch, y },
        });
        edges.push([
          t.id,
          child.id,
          child.link,
          child.color,
          child.active,
          { top: top - 20 },
        ]);
      });
      cursor = top + rows * step + 12;
      points.push(mid);
    }
    const center = points.length
      ? (points[0] + points.at(-1)) / 2
      : cursor + height / 2;
    if (!points.length) cursor += step;
    node.position = { x, y: center - height / 2 };
    return center;
  }
  place(top, 0);
  return { nodes, edges };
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
