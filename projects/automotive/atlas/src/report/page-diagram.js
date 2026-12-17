// The layout consumes page identities and their actual incoming edges.
// Shared destinations expand in place, without adding new page identities.
const palette = [
  ["#694ca8", "#f1ecfc"],
  ["#995717", "#fff2dd"],
  ["#225bc5", "#eaf1ff"],
  ["#087362", "#e0f5ef"],
  ["#38547d", "#e7eff9"],
];
const esc = (t) =>
  String(t)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const box = (x, y, w, h, fill, stroke = "none", r = 8) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${stroke}"/>`;
const txt = (x, y, t, s = 16, c = "#142f50", weight = 500, anchor = "start") =>
  `<text x="${x}" y="${y}" font-size="${s}" font-weight="${weight}" fill="${c}" text-anchor="${anchor}">${esc(t)}</text>`;

const size = (s, w, px = 17) =>
  Math.min(
    px,
    Math.floor(
      w /
        Array.from(s).reduce(
          (a, c) => a + (c.charCodeAt(0) > 255 ? 1 : 0.6),
          0,
        ),
    ),
  );
function lines(labels, max) {
  const result = [];
  for (const label of labels) {
    const last = result.at(-1);
    if (!last || last.length + label.length + 1 > max) result.push(label);
    else result[result.length - 1] += "、" + label;
  }
  return result;
}
// pageId describes identity. Each occurrence still renders its own ordered descendants.
export function pageDiagram(m, mobile = false, slot = null, channel = null) {
  const full = slot === null,
    W = mobile ? 360 : 1400,
    pad = mobile ? 10 : 24;
  const items = m.pages,
    byId = new Map(items.map((p) => [p.id, p])),
    parts = [],
    outline = [],
    links = [],
    visible = new Set(),
    anchors = {};
  let top = mobile ? 12 : 18;
  function tag(
    p,
    x,
    y,
    width,
    h,
    body,
    entries = [],
    title = p.title,
    section = "",
  ) {
    visible.add(p.id);
    parts.push(
      `<g role="button" tabindex="0" aria-label="${esc(title)}" data-pid="${p.id}" data-x="${x}" data-y="${y}" data-entries="${esc(entries.join(" "))}" data-section="${section}"><title>${esc(title)}</title>${body}</g>`,
    );
  }
  if (full && !mobile) {
    parts.push(
      txt(pad, top + 22, "鸿蒙智行   /   页面信息架构", 23, "#17385e", 690),
      txt(
        W - pad,
        top + 21,
        m.name + "   ·   " + items.length + " 个页面   ·   Android 3.0.4.260",
        16,
        "#496485",
        520,
        "end",
      ),
    );
    top += 42;
    parts.push(
      txt(
        pad,
        top + 13,
        "底部导航     " + m.tabNames.join("    /    "),
        16,
        "#24496b",
        630,
      ),
      txt(
        W - pad,
        top + 13,
        "从上到下、同行从左到右。折线表示结构，浅灰为可见内容，浅黄为页内状态。",
        15,
        "#526986",
        500,
        "end",
      ),
    );
    top += 32;
  }
  const dims = (level) => {
    const x =
      pad +
      4 +
      (mobile
        ? (level - 1) * 15
        : Math.min(4, level - 1) * 262 + Math.max(0, level - 5) * 21);
    return {
      x,
      w: mobile ? W - x - pad - 4 : level >= 5 ? W - x - pad - 4 : 224,
    };
  };
  function connect(from, to, source, target, tentative) {
    if (!from) return;
    const d =
      to.x >= from.x + from.w + 24
        ? `M${from.x + from.w} ${from.y + 20}H${to.x - 20}V${to.y + 20}H${to.x}`
        : `M${from.x + 7} ${from.y + 20}V${to.y + 20}H${to.x}`;
    links.push(
      `<path ${source && target ? `data-from="${source}" data-to="${target}"` : ""} d="${d}" fill="none" ${tentative ? 'stroke-dasharray="5 4"' : ""} stroke="${tentative ? "#aa7119" : from.ink}" stroke-opacity=".72" stroke-linejoin="round" stroke-width="1.6"/>`,
    );
  }
  function node(
    level,
    i,
    parent,
    title,
    sub = [],
    type = "area",
    page = null,
    entries = [],
    section = "",
    from = null,
  ) {
    const [ink, tint] = palette[i] || ["#97611d", "#fff4dc"];
    const { x, w } = dims(level),
      y = top,
      pos = { x, w, y, ink };
    const home = type === "home",
      focus = type === "channel",
      normal = type === "page";
    pos.path = parent?.path || [];
    if (home || normal || focus) pos.path = [...pos.path, { title, x, y }];
    outline.push({ y, path: pos.path });
    const h = 42 + sub.length * 21;
    const fill = home
      ? ink
      : focus
        ? tint
        : normal
          ? level === 2
            ? tint
            : "#fff"
          : type === "state"
            ? "#fff9ec"
            : "#f6f8fb";
    const edge =
      home || focus || (normal && level === 2)
        ? ink
        : normal
          ? "#bdcee1"
          : type === "state"
            ? "#e8ce9f"
            : "#dee6f0";
    const label =
      (mobile && (home || normal || focus) && i >= 0 ? level + "级 · " : "") +
      title;
    let body =
      box(x, y, w, h, fill, edge, 8) +
      txt(
        x + 13,
        y + 26,
        label,
        size(label, w - 25, home ? 20 : focus ? 19 : 17),
        home
          ? "white"
          : focus
            ? ink
            : normal
              ? "#16304e"
              : type === "state"
                ? "#835521"
                : "#455e79",
        home || focus ? 670 : 590,
      );
    sub.forEach(
      (s, j) =>
        (body += txt(
          x + 13,
          y + 47 + 21 * j,
          s,
          size(s, w - 25, 15),
          home ? "#fff" : "#4b607b",
          480,
        )),
    );
    if (page) tag(page, x, y, w, h, body, entries, label, section);
    else
      parts.push(
        `<g data-panel="${esc(title)}" data-section="${section}" data-y="${y}">${body}</g>`,
      );
    connect(parent, pos, from, page?.id, type === "lead");
    if (mobile || level >= 5) top += h + 10;
    return { ...pos, bottom: y + h + 10 };
  }
  function close(n) {
    top = Math.max(top, n.bottom);
  }
  function area(level, i, parent, title, labels, type, section) {
    const { w } = dims(level);
    const caption =
      type === "state" ? labels : lines(labels, Math.floor((w - 26) / 15));
    const n = node(level, i, parent, title, caption, type, null, [], section);
    close(n);
  }
  function contents(p, pos, level, i, rows, trail, section) {
    // Consecutive unrecorded labels occupy one block. Never move them across a recorded entry.
    for (const r of rows) {
      const buffer = [];
      const flush = () => {
        if (buffer.length) {
          area(level, i, pos, r.area, buffer.splice(0), "area", section);
        }
      };
      for (const it of r.items) {
        if (!it.target && !it.state) {
          buffer.push(it.label);
          continue;
        }
        flush();
        if (it.state) {
          const popup = p.states.find((s) => s.entryId === it.entry);
          const label =
            it.label === it.state ? it.label : it.label + " · " + it.state;
          area(
            level,
            i,
            pos,
            label,
            [popup.kind, ...(popup.contents || [])],
            "state",
            section,
          );
        } else {
          branch(byId.get(it.target), level, i, pos, trail, section, it.label);
        }
      }
      flush();
    }
  }
  function branch(p, level, i, parent, trail = [], section = "", trigger = "") {
    if (trail.includes(p.id)) throw Error("Page cycle " + p.title);
    const path = [...trail, p.id],
      from = trail.at(-1),
      visits = p.visits.filter((v) => (from ? v.from === from : !v.from));
    const remarks = [];
    if (trigger && trigger !== p.title) remarks.push("入口 · " + trigger);
    if (!p.order.length)
      for (const kind of ["页内", "浮层"]) {
        const names = [
          ...new Set(
            p.states.filter((s) => s.kind === kind).map((s) => s.label),
          ),
        ];
        if (names.length)
          remarks.push(
            ...lines(names, 12).map((t, j) => (j ? t : kind + " · " + t)),
          );
      }

    const pos = node(
      level,
      i,
      parent,
      p.title,
      remarks,
      from ? "page" : "home",
      p,
      visits.map((v) => v.entryId),
      section,
      from,
    );
    if (p.root && p.slot === 0) {
      for (const c of m.channels.filter((c) => !channel || c.id === channel)) {
        const sub = node(
          level + 1,
          i,
          pos,
          c.label,
          c.gap ? ["未采到选中画面"] : [],
          "channel",
          null,
          [],
          c.id,
        );
        if (c.gap)
          area(
            level + 2,
            i,
            sub,
            "频道内容待补",
            ["缺同一账号下的切换画面"],
            "area",
            c.id,
          );
        else contents(p, sub, level + 2, i, c.rows, path, c.id);
        if (c.lead)
          area(
            level + 2,
            i,
            sub,
            c.lead.label + " · 待核",
            ["用户补充", "缺区块位置与点击画面"],
            "lead",
            c.id,
          );
        close(sub);
      }
    } else if (p.order.length)
      contents(p, pos, level + 1, i, p.order, path, section);
    else
      for (const id of p.children)
        branch(byId.get(id), level + 1, i, pos, path, section);
    close(pos);
  }
  for (let i = 0; i < 5; i++) {
    if (!full && slot !== i) continue;
    const home = items.find((p) => p.root && p.slot === i),
      [ink, tint] = palette[i];
    anchors[i] = top;
    if (!mobile) {
      const headings =
        i === 0
          ? [
              "一级 · 底部导航",
              "二级 · 频道",
              "三级 · 频道内入口",
              "四级",
              "五级及以下",
            ]
          : [
              "一级 · 底部导航",
              "二级 · 本页入口",
              "三级",
              "四级",
              "五级及以下",
            ];
      const count = home
        ? i === 0 &&
          channel &&
          channel !== "recommend" &&
          !(channel === "square" && m.batch === "r03")
          ? 3
          : home.children.length
            ? 5
            : i === 0
              ? 3
              : 2
        : i === 0
          ? 3
          : 1;
      parts.push(box(12, top, W - 24, 37, tint, "none", 8));
      headings
        .slice(0, count)
        .forEach((label, j) =>
          parts.push(
            txt(
              dims(j + 1).x + 12,
              top + 24,
              label,
              16,
              j === 0 ? ink : "#49607b",
              590,
            ),
          ),
        );
      top += 51;
    }
    if (!home) {
      parts.push(
        txt(
          pad + 8,
          top + 24,
          m.tabNames[i] + "首页 · 本批未采到",
          17,
          "#815d2b",
          590,
        ),
      );
      top += 48;
      if (i === 0 && m.batch === "r04") {
        const sub = node(2, 0, null, "广场", ["仅见频道画面"], "channel");
        contents(null, sub, 3, i, m.channels[2].rows, [], "square");
        close(sub);
      }
    } else branch(home, 1, i, null);
    top += 14;
  }
  const orphan = items.filter((p) => !p.level);
  if ((full || slot === -1) && orphan.length) {
    anchors.gaps = top;
    outline.push({ y: top, path: [] });
    parts.push(
      txt(
        pad,
        top + 26,
        "归属待核   /   " + orphan.length + " 个页面",
        20,
        "#825719",
        650,
      ),
    );
    top += 36;
    parts.push(
      txt(
        pad,
        top + 15,
        mobile
          ? "全样本单列，不归属当前栏。"
          : "按截图内容分组查找。组名仅便于检索，未确认页面从哪一栏进入。",
        15,
        "#705d44",
      ),
    );
    top += 32;
    const partial = orphan.filter((p) => !p.parent && p.children.length);
    if (partial.length) {
      parts.push(
        txt(
          pad,
          top + 17,
          "仅录到中段  ·  缺首页至预约服务的操作",
          15,
          "#905812",
          620,
        ),
      );
      top += 32;
      partial.forEach((p) => branch(p, 1, -1, null));
    }
    outline.push({ y: top, path: [] });
    const groups = new Map();
    for (const p of orphan.filter((p) => !visible.has(p.id))) {
      if (!groups.has(p.group)) groups.set(p.group, []);
      groups.get(p.group).push(p);
    }
    for (const [key, list] of groups) {
      parts.push(txt(pad + 3, top + 24, key, 16, "#526986", 620));
      if (mobile) top += 35;
      const cols = mobile ? 1 : 5,
        gap = 10,
        left = mobile ? pad : 180,
        bw = (W - left - pad - (cols - 1) * gap) / cols;
      list.forEach((p, i) => {
        const x = left + (i % cols) * (bw + gap),
          y = top + Math.floor(i / cols) * 48;
        tag(
          p,
          x,
          y,
          bw,
          39,
          box(x, y, bw, 39, "#fffdf8", "#dfd1bb", 6) +
            txt(
              x + 12,
              y + 26,
              p.title,
              size(p.title, bw - 45, 16),
              "#463f32",
              550,
            ) +
            (p.states.length
              ? txt(
                  x + bw - 8,
                  y + 25,
                  "+" + p.states.length,
                  14,
                  "#7f611f",
                  550,
                  "end",
                )
              : ""),
        );
      });
      top += Math.ceil(list.length / cols) * 48 + 6;
    }
  }
  if (full && visible.size !== items.length)
    throw Error("Page coverage mismatch");
  const H = top + 16;
  return {
    width: W,
    height: H,
    anchors,
    outline,
    svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="PingFang SC,Microsoft YaHei,sans-serif" aria-label="鸿蒙智行页面层级"><title>鸿蒙智行 · ${esc(m.name)} · 页面框架</title>${box(0, 0, W, H, "#fff")}${links.join("")}${parts.join("")}</svg>`,
  };
}
