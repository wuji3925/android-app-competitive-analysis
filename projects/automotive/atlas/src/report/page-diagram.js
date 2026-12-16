// The layout consumes page identities and their actual incoming edges.
// Duplicate destinations are links to a primary node, never copies of its subtree.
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
const digits = ["一", "二", "三", "四", "五"];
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
export function pageDiagram(m, mobile = false, slot = 0) {
  const W = mobile ? 360 : 1400,
    pad = mobile ? 10 : 24,
    col = 270,
    w = 226;
  const items = m.pages,
    byId = new Map(items.map((p) => [p.id, p])),
    parts = [],
    links = [];
  let top = mobile ? 12 : 22;
  const visible = new Set(),
    anchors = {};
  const tag = (p, x, y, width, h, body, ref = false, entries = []) => {
    if (!ref) {
      if (visible.has(p.id)) throw Error("Duplicate page " + p.title);
      visible.add(p.id);
    }
    parts.push(
      `<g role="button" tabindex="0" aria-label="${esc(p.title)}" ${ref ? "data-ref" : "data-pid"}="${p.id}" data-x="${x}" data-y="${y}" data-entries="${esc(entries.join(" "))}"><title>${esc(p.title + " · " + p.visits.map((v) => v.trail.join(" / ")).join(" ｜ "))}</title>${body}</g>`,
    );
  };
  if (!mobile) {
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
        "折线表示页面层级      ↗  共用页引用      页内切换与浮层不增加页级",
        15,
        "#526986",
        500,
        "end",
      ),
    );
    top += 32;
  }
  function edge(parent, x, y, source, target) {
    const d = mobile
      ? `M${parent.x + 8} ${parent.y + 18}V${y + 19}H${x}`
      : `M${parent.x + w} ${parent.y + 21}H${x - 24}V${y + 21}H${x}`;
    links.push(
      `<path data-from="${source}" data-to="${target}" d="${d}" fill="none" stroke="${parent.color}" stroke-linejoin="round" stroke-width="1.65"/>`,
    );
  }
  function branch(p, level, i, prev, ref = false, visits = [], local = false) {
    const [ink, tint] = palette[i] || ["#906019", "#fff4dc"];
    const x = pad + 4 + (level - 1) * (mobile ? 17 : col),
      y = top,
      ww = mobile ? W - x - pad : w;
    const stateLines = ["页内", "浮层"].flatMap((kind) =>
      lines(
        [
          ...new Set(
            p.states.filter((s) => s.kind === kind).map((s) => s.label),
          ),
        ],
        12,
      ).map((a, j) => (j ? "" : kind + " · ") + a),
    );
    const isHome = p.root && !ref;
    const note = ref
      ? "↗ 共用"
      : isHome
        ? ""
        : visits.length > 1
          ? visits.length + " 入口"
          : p.visits.length > 1 && p.visits.every((v) => v.from)
            ? "共用"
            : "";
    const annotation = visits.find((a) => a.via.length)?.via.at(-1);
    const origins = [
      ...new Set(
        p.visits
          .filter((v) => v.traced && v.slot !== i && (!p.root || v.root))
          .map((v) => m.tabNames[v.slot]),
      ),
    ];
    const remarks = [
      ...(annotation ? ["经页内「" + annotation + "」"] : []),
      ...(!isHome && origins.length ? ["另见 · " + origins.join("、")] : []),
      ...(ref ? [] : stateLines),
    ];
    const h = 42 + remarks.length * 20;
    const base = isHome ? ink : ref ? "#f6f9ff" : level === 2 ? tint : "#fff";
    const nameColor = isHome ? "white" : ref ? "#305eb2" : "#193752";
    const title =
      (mobile && !local ? digits[level - 1] + "级 · " : "") + p.title;
    let content =
      box(
        x,
        y,
        ww,
        h,
        base,
        isHome ? ink : ref ? "#98b6ef" : level === 2 ? ink : "#c7d5e5",
        8,
      ) +
      txt(
        x + 12,
        y + 27,
        title,
        size(title, ww - (note ? 80 : 24), isHome ? 20 : 17),
        nameColor,
        level <= 2 ? 650 : 540,
      );
    if (note)
      content += txt(
        x + ww - 10,
        y + 26,
        note,
        14,
        isHome ? "white" : ref ? "#2557ac" : ink,
        580,
        "end",
      );
    remarks.forEach(
      (s, j) =>
        (content += txt(
          x + 12,
          y + 46 + 20 * j,
          s,
          size(s, ww - 24, 14),
          isHome ? "#fff" : "#546683",
        )),
    );
    tag(
      p,
      x,
      y,
      ww,
      h,
      content,
      ref,
      visits.map((v) => v.entryId),
    );
    if (prev) edge(prev, x, y, prev.id, p.id);
    if (ref) {
      top += h + 10;
      return;
    }
    const start = top;
    top += mobile ? h + 10 : 0;
    const children = p.children
      .map((id) => byId.get(id))
      .map((c) => ({ c, entries: c.visits.filter((v) => v.from === p.id) }));
    if (isHome)
      children.sort((a, b) => b.c.children.length - a.c.children.length);
    for (const { c, entries } of children) {
      const isRef = !entries.some((a) => a.entryId === c.primary);
      branch(
        c,
        level + 1,
        i,
        { x, y, id: p.id, color: ink },
        isRef,
        entries,
        local,
      );
    }
    top = Math.max(top, start + h + 10);
  }
  for (let i = 0; i < 5; i++) {
    if (mobile && i !== slot) continue;
    const home = items.find((p) => p.root && p.slot === i),
      [ink, tint] = palette[i];
    anchors[i] = top;
    if (!mobile) {
      parts.push(box(12, top, W - 24, 38, tint, "none", 7));
      const maxLevel = Math.max(
        1,
        ...items.flatMap((p) =>
          p.visits.filter((v) => v.traced && v.slot === i).map((v) => v.level),
        ),
      );
      digits
        .slice(0, maxLevel)
        .forEach((v, j) =>
          parts.push(
            txt(
              pad + 15 + j * col,
              top + 25,
              j === 0
                ? "0" + (i + 1) + "    " + m.tabNames[i] + "   /   一级首页"
                : v + "级页面",
              16,
              j === 0 ? ink : "#47627e",
              j === 0 ? 670 : 510,
            ),
          ),
        );
      if (maxLevel === 1)
        parts.push(
          txt(
            pad + 15 + col,
            top + 25,
            home ? "本页内容 · 未录到跨页操作" : "缺首页截图",
            15,
            ink,
            550,
          ),
        );
      top += 52;
    }
    if (!home) {
      parts.push(
        txt(
          pad + 8,
          top + 24,
          m.tabNames[i] + "首页 · 本批未采到",
          17,
          "#8d5a24",
          600,
        ),
      );
      top += 48;
    } else {
      const y = top;
      branch(
        home,
        1,
        i,
        null,
        false,
        home.visits.filter((v) => v.root),
      );
      if (m.batch === "r03" && !mobile) {
        const labels = home.areas.flatMap((area) => [
          area.name,
          ...lines(area.labels, 13),
        ]);
        const left = pad + 4,
          sy = y + 42 + new Set(home.states.map((s) => s.kind)).size * 20 + 22,
          ht = labels.length * 21 + 22;
        parts.push(box(left, sy, w, ht, "#f7f9fd", "#e2e8f1"));
        labels.forEach((t, j) => {
          const head = home.areas.some((a) => a.name === t);
          parts.push(
            txt(
              left + 12,
              sy + 25 + 21 * j,
              t,
              14,
              head ? ink : "#49627d",
              head ? 630 : 470,
            ),
          );
        });
        top = Math.max(top, sy + ht + 10);
      }
      if (m.batch !== "r03") {
        const full = mobile ? W - 2 * pad : W - col - pad * 2;
        const x = mobile ? pad : pad + col + 4;
        let py = home.children.length || mobile ? top + 4 : y;
        const rows = home.areas.flatMap((a) =>
          lines(a.labels, mobile ? 14 : 49).map((text, j) => [
            j ? "" : a.name,
            text,
          ]),
        );
        const ht = 46 + rows.length * 25;
        parts.push(
          box(x, py, full, ht, "#f7f9fc", "#e2e9f1"),
          txt(
            x + 12,
            py + 24,
            "首页可见入口  ·  不据此推断落点",
            15,
            "#47627e",
            620,
          ),
        );
        rows.forEach(([area, text], j) =>
          parts.push(
            txt(x + 12, py + 51 + 25 * j, area, 14, ink, 600),
            txt(
              x + (mobile ? 97 : 126),
              py + 51 + 25 * j,
              text,
              mobile ? 14 : 16,
            ),
          ),
        );
        top = Math.max(top, py + ht + 10);
      }
    }
    top += 10;
  }
  const orphan = items.filter((p) => !p.level);
  if (orphan.length) {
    anchors.gaps = top;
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
      partial.forEach((p) => branch(p, 1, -1, null, false, [], true));
    }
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
  if (!mobile && visible.size !== items.length)
    throw Error("Page coverage mismatch");
  const H = top + 16;
  return {
    width: W,
    height: H,
    anchors,
    svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="PingFang SC,Microsoft YaHei,sans-serif" aria-label="鸿蒙智行页面层级"><title>鸿蒙智行 · ${esc(m.name)} · 页面框架</title>${box(0, 0, W, H, "#fff")}${links.join("")}${parts.join("")}</svg>`,
  };
}
