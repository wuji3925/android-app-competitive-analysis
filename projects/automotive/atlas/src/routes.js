import { esc } from "./model.js";
export const palette = ["#7653ba", "#b75b30", "#235ed3", "#08796d", "#455883"];
export const ports = ["Android", "HarmonyOS", "iOS", "WAP", "微信小程序"];
export const roles = {
  r06: "已绑车 · 离线",
  r03: "已登录未绑车",
  r04: "已登录未绑车",
};
export function routeModel(scope, edits = []) {
  const raw = scope.items,
    base = new Map(raw.map((n) => [n.entryId, n]));
  const map = new Map(base);
  const actions = new Set(raw.map((n) => n.trigger));
  for (const e of edits.filter((e) => e.batch === scope.batch)) {
    const { entryId, parentId, template, trigger } = e;
    const parent = map.get(parentId),
      old = map.get(entryId),
      item = base.get(template);
    if (
      !item ||
      !parent ||
      parent.status === "待补" ||
      item.status === "首页可见" ||
      item.status === "待补" ||
      !actions.has(trigger) ||
      (old && (old.template || old.entryId) !== template) ||
      (!old && !/^U-[a-f0-9-]{36}$/.test(entryId))
    )
      throw Error("入口不在本批可用范围内");
    let seen = parent;
    while (seen) {
      if (seen.entryId === entryId) throw Error("不能移动到自身或下级");
      seen = map.get(seen.parentId);
    }
    if (
      ["浮层", "页内"].includes(item.kind) &&
      item.pageId &&
      parent.pageId !== item.pageId
    )
      throw Error("页内状态不能移到其他页面");
    if (
      entryId === template &&
      parentId === item.parentId &&
      trigger === item.trigger
    ) {
      map.set(entryId, item);
      continue;
    }
    map.set(entryId, {
      ...item,
      entryId,
      template,
      parentId,
      trigger,
      pageId: item.pageId || parent.pageId,
      sourcePageId: parent.pageId,
      sourceStateId: null,
      slot: parent.slot,
      action: "触发待核",
      steps: [],
      returns: [],
      frames: [],
      repeats: [],
      stateId: null,
      status: "人工待核",
      hint: null,
    });
  }
  const items = [...map.values()];
  const roots = items.filter((n) => ["首页可见", "待补"].includes(n.status));
  const trail = (n) => {
    const a = [];
    while (n) {
      a.unshift(n);
      n = map.get(n.parentId);
    }
    return a;
  };

  const pending = (n) =>
    items.filter((v) => v.slot === n.slot && v.status === "归属待核");
  const path = (n) => {
    const a = trail(n);
    return (
      (a[0].status === "归属待核"
        ? roots[n.slot].label + " › 归属待核 › "
        : "") + a.map((v) => v.label).join(" › ")
    );
  };
  for (const n of items)
    if (n.parentId) {
      const a = trail(n),
        parent = map.get(n.parentId);
      if (!parent || a.length > 32) throw Error("请检查入口层级");
      const slot = a[0].slot;
      if (slot !== n.slot) map.set(n.entryId, { ...n, slot });
    }
  const all = [...map.values()];
  const verified = (n) =>
    trail(n).every((t) => ["实录", "首页可见"].includes(t.status));
  function stats(root) {
    const group = all.filter(
      (n) => (!root || root.slot === n.slot) && verified(n),
    );
    const direct = group.filter((n) => n.parentId && trail(n).length === 2);
    const pageCount = new Set(
      group
        .filter((t) => t.kind !== "浮层" && t.kind !== "页内")
        .map((t) => t.pageId),
    ).size;
    const observed = new Set(
      all
        .filter(
          (t) =>
            (!root || root.slot === t.slot) &&
            t.pageId &&
            t.stateId &&
            ["页面", "首页", "网页"].includes(t.kind),
        )
        .map((t) => t.pageId),
    ).size;
    return {
      pageCount,
      observed,
      direct: direct.length,
      branch: group.filter((t) => t.parentId).length - direct.length,
      awaiting: all.filter(
        (t) =>
          (!root || root.slot === t.slot) &&
          !verified(t) &&
          t.status !== "待补",
      ).length,
    };
  }
  return {
    all,
    roots,
    map,
    children: (n) => all.filter((t) => t.parentId === n.entryId),
    pending,
    trail,
    path,
    verified,
    stats,
    scope,
  };
}
export function snapshot(scopes, edits, where) {
  const entries = [];
  for (const s of Object.values(scopes)) {
    const m = routeModel(s, edits);
    for (const n of m.all)
      entries.push({
        ...n,
        frames: undefined,
        returns: n.returns.map(({ frames, ...r }) => r),
        path: m.path(n),
        reachable: m.verified(n),
      });
  }
  return {
    schema: "hima.routes.v1",
    version: "3.0.4.260",
    where,
    edits,
    entries,
  };
}
export function restore(file, scopes) {
  if (
    file.version !== "3.0.4.260" ||
    !Array.isArray(file.edits) ||
    file.edits.length > 1000
  )
    throw Error("版本或编辑数量不符");
  const edits = file.edits.map(
    ({ batch, entryId, parentId, template, trigger }) => {
      if (!Object.hasOwn(scopes, batch)) throw Error("未知批次");
      return { batch, entryId, parentId, template, trigger };
    },
  );
  const { batch, platform, entryId } = file.where;
  if (
    !ports.includes(platform) ||
    !Object.hasOwn(scopes, batch) ||
    (entryId && !routeModel(scopes[batch], edits).map.has(entryId))
  )
    throw Error("定位信息无效");
  const clean = snapshot(scopes, edits, { batch, platform, entryId });
  if (JSON.stringify(clean.entries) !== JSON.stringify(file.entries))
    throw Error("快照与原始证据或入口路径不一致");
  return clean;
}
export function mapSvg(m) {
  const cols = m.roots.map((r) => {
    const rows = [];
    function add(n, level) {
      rows.push([n, level]);
      m.children(n).forEach((c) => add(c, level + 1));
    }
    m.children(r).forEach((c) => add(c, 0));
    const pending = m.pending(r);
    if (pending.length) {
      rows.push([null, 0]);
      pending.forEach((c) => add(c, 0));
    }
    return rows;
  });
  const h = 280 + Math.max(...cols.map((c) => c.length), 1) * 52;
  const text = (x, y, t, size = 17, c = "#182c48", weight = 450) =>
    `<text x="${x}" y="${y}" font-size="${size}" fill="${c}" font-weight="${weight}">${esc(String(t))}</text>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2400 ${h}" width="2400" height="${h}" font-family="PingFang SC,Microsoft YaHei,sans-serif"><rect width="100%" height="100%" fill="#f2f6fb"/>${text(30, 55, "鸿蒙智行   /   底部导航全景", 36, "#142747", 650)}${text(32, 94, "Android 3.0.4.260     " + m.scope.role + "     " + m.scope.batch + "      ·      →  实录操作      ┄  归属待核，缺前后帧      ·      层级不代表系统返回", 20)}
 ${cols
   .map((rows, i) => {
     const x = i * 475 + 20,
       r = m.roots[i],
       c = palette[i];
     return (
       `<rect x="${x}" y="124" width="460" height="${h - 143}" fill="white" rx="17"/>` +
       text(
         x + 18,
         165,
         r.label +
           "   /   " +
           (r.stateId ? m.stats(r).direct + " 个直接入口" : "待补"),
         24,
         c,
         650,
       ) +
       text(x + 18, 195, r.controls.join(" · "), 15) +
       rows
         .map(([n, l], j) => {
           const y = 242 + j * 52,
             dx = x + 18 + Math.min(l, 8) * 16;
           return !n
             ? text(dx, y, "归属待核 · 缺入口与落点的连续记录", 16, "#986224")
             : text(
                 dx,
                 y,
                 (n.status === "实录" ? "→ " : "┄ ") +
                   n.label +
                   "  " +
                   (n.kind === "页面" ? "" : n.kind),
                 17,
                 c,
                 580,
               ) +
                 text(
                   dx + 17,
                   y + 20,
                   [n.trigger, n.status, ...n.steps].join("  "),
                   13,
                   "#556882",
                 );
         })
         .join("")
     );
   })
   .join("")}</svg>`;
}
