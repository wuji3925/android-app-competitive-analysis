export const colors = [
  "#8755be",
  "#2872cd",
  "#078680",
  "#b86124",
  "#3461d7",
  "#168362",
  "#ad5770",
  "#6556d5",
  "#c55834",
  "#517188",
];
export const status = {
  已验证: "#128166",
  部分验证: "#b16a09",
  条件受限: "#98599d",
  仅说明: "#346aa3",
  未覆盖: "#707989",
  需本人: "#b44b4b",
  入口可见: "#547492",
  待验证: "#64748b",
};
export const labels = ["验", "部", "限", "说", "缺", "人", "入", "待"];
export const esc = (x) =>
  String(x ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
export const index = (a) => Object.fromEntries(a.map((v) => [v.id, v]));
export function sync(d) {
  const ev = index(d.evidence);
  d.gaps = d.gaps.filter((g) => !g.target.startsWith("F-"));
  for (const f of d.functions) {
    f.screens = [...new Set(f.evidence.map((e) => ev[e]?.screen))];
    if (f.status !== "已验证" && f.status !== "入口可见")
      d.gaps.push({
        id: "G-" + f.id.slice(2),
        target: f.id,
        name: f.name,
        reason: f.condition,
        task: f.follow,
        evidence: f.evidence,
        status: f.status,
      });
  }
  for (const s of d.screens)
    s.evidence = d.evidence.filter((e) => e.screen === s.id).map((e) => e.id);
  const ms = index(d.modules),
    links = {};
  for (const f of d.functions)
    for (const e of [...f.evidence, ...f.related])
      (links[e] ??= new Set()).add(ms[f.parent]?.parent);
  for (const s of d.states) s.domains = [...(links[s.evidence[0]] || [])];
  return d;
}
export function check(d) {
  if (!d?.app?.id || d.schema !== 1) throw Error("需要 v1 工作台 JSON");
  const used = new Set();
  for (const section of [
    "domains",
    "modules",
    "functions",
    "screens",
    "states",
    "evidence",
    "entries",
    "edges",
    "journeys",
    "gaps",
  ]) {
    if (!Array.isArray(d[section])) throw Error("缺少 " + section);
    for (const item of d[section]) {
      if (!item.id || used.has(item.id)) throw Error("编号冲突 " + item.id);
      used.add(item.id);
    }
  }
  const ev = index(d.evidence),
    st = index(d.states),
    sc = index(d.screens),
    ed = index(d.edges),
    m = index(d.modules),
    b = index(d.domains);
  for (const a of d.modules) if (!b[a.parent]) throw Error("业务域缺失");
  for (const f of d.functions)
    if (
      !Array.isArray(f.related) ||
      !m[f.parent] ||
      !f.name ||
      !status[f.status] ||
      (!f.evidence?.length && f.status === "已验证") ||
      f.evidence.concat(f.related).some((i) => !ev[i]) ||
      (f.status === "已验证" &&
        f.evidence.every((i) => ev[i].version === "未知"))
    )
      throw Error("请检查归属与证据 " + f.id);
  for (const e of d.evidence)
    if (
      !sc[e.screen] ||
      !st[e.state] ||
      !st[e.state].evidence.includes(e.id) ||
      st[e.state].screen !== e.screen
    )
      throw Error("页面关联错误 " + e.id);
  for (const x of [
    ...d.entries,
    ...d.edges,
    ...d.states,
    ...d.journeys,
    ...d.screens,
    ...d.gaps,
  ])
    if (x.evidence?.some((i) => !ev[i])) throw Error("缺证 " + x.id);
  for (const e of d.edges)
    if (
      !st[e.source] ||
      !st[e.target] ||
      !e.action ||
      e.evidence[0] !== st[e.source].evidence[0] ||
      e.evidence[1] !== st[e.target].evidence[0]
    )
      throw Error("跳转无效 " + e.id);
  for (const j of d.journeys)
    if (
      j.path.some(
        (k, i) =>
          !ed[k] ||
          ed[k].evidence[0] !== j.evidence[i] ||
          ed[k].evidence[1] !== j.evidence[i + 1],
      )
    )
      throw Error("旅程断步 " + j.id);
  return d;
}
export function csv(a, fields) {
  return (
    "\ufeff" +
    [
      Object.values(fields),
      ...a.map((x) => Object.keys(fields).map((k) => x[k])),
    ]
      .map((row) =>
        row
          .map(
            (x) =>
              '"' +
              String(x ?? "")
                .replace(/^[=+@\-\t\r]/, "'$&")
                .replaceAll('"', '""') +
              '"',
          )
          .join(","),
      )
      .join("\r\n")
  );
}
export const listCSV = (d) =>
  csv(
    d.functions.map((f) => ({
      ...f,
      module: d.modules.find((m) => m.id === f.parent).name,
      domain: d.domains.find(
        (b) => b.id === d.modules.find((m) => m.id === f.parent).parent,
      ).name,
    })),
    {
      id: "编号",
      domain: "业务域",
      module: "模块",
      name: "功能",
      goal: "目标",
      status: "验证状态",
      role: "身份",
      vehicle: "车辆",
      condition: "限制",
      desc: "观察",
      screens: "页面",
      evidence: "证据",
      related: "其他条件线索",
      follow: "补测",
      note: "备注",
    },
  );
export const gapCSV = (d) =>
  csv(d.gaps, {
    id: "编号",
    target: "目标编号",
    name: "待复查",
    status: "状态",
    reason: "原因",
    task: "补测条件",
    evidence: "证据",
  });
export function poster(d, xml = false) {
  const W = 2350,
    col = 454,
    svg = [],
    cells = [];
  let count = 0;
  function block(
    x,
    y,
    w,
    h,
    bg,
    r = 12,
    text = "",
    size = 22,
    color = "#1c293e",
    weight = 500,
    border = "none",
  ) {
    if (bg !== "none")
      svg.push(
        `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${bg}" stroke="${border}" rx="${r}"/>`,
      );
    if (text)
      svg.push(
        `<text x="${x + 12}" y="${y + h / 2 + size * 0.35}" font-size="${size}" font-weight="${weight}" fill="${color}">${esc(text)}</text>`,
      );
    let id = "N" + ++count;
    cells.push(
      `<mxCell id="${id}" value="${esc(text)}" style="rounded=${r ? 1 : 0};fillColor=${bg};strokeColor=${border};fontColor=${color};align=left;spacingLeft=10;fontSize=${size};fontStyle=${weight >= 600 ? 1 : 0};" vertex="1" parent="1"><mxGeometry x="${x}" y="${y}" width="${w}" height="${h}" as="geometry"/></mxCell>`,
    );
    return id;
  }
  function line(x, y, u, v, a, b) {
    svg.push(
      `<path d="M${x} ${y} V${v} H${u}" stroke="#bdcbd9" stroke-width="2" fill="none"/>`,
    );
    if (a && b)
      cells.push(
        `<mxCell id="L${++count}" style="edgeStyle=orthogonalEdgeStyle;endArrow=none;strokeColor=#bdcbd9;exitX=0;exitY=0.5;entryX=0;entryY=0.5;" edge="1" parent="1" source="${a}" target="${b}"><mxGeometry relative="1" as="geometry"/></mxCell>`,
      );
  }
  const note = (x, y, t, w = 410, size = 22, c = "#546379", b = 500) =>
    block(x, y, w, size + 12, "none", 0, t, size, c, b);
  const standard = d.functions.filter((f) => f.industry);
  note(
    45,
    36,
    d.app.name + "   /   产品信息架构全景",
    1330,
    48,
    "#152239",
    700,
  );
  note(
    47,
    118,
    `${d.app.platform}   ${d.app.version}     ·     ${d.app.date}     /     ${standard.length} 个行业检查项     ·     ${d.functions.length - standard.length} 个独立补充入口`,
    1330,
    24,
  );
  Object.keys(status).forEach((s, i) =>
    note(
      1410 + 219 * (i % 4),
      47 + Math.floor(i / 4) * 53,
      labels[i] + "   " + s,
      210,
      23,
      status[s],
      600,
    ),
  );
  let top = 205;
  for (let row = 0; row < d.domains.length; row += 5) {
    let bottom = 0;
    for (const [k, dom] of d.domains.slice(row, row + 5).entries()) {
      const x = 50 + col * k,
        c = colors[(row + k) % 10];
      let y = top;
      const mods = d.modules.filter((m) => m.parent === dom.id);
      const root = block(x, y, 433, 67, c, 16, dom.name, 30, "white", 650);
      y += 82;
      let py = y - 15;
      for (const m of mods) {
        const mid = block(
          x + 21,
          y,
          412,
          43,
          "#e7ecf3",
          8,
          m.name,
          23,
          "#243451",
          600,
        );
        line(x + 9, py, x + 21, y + 21, root, mid);
        py = y + 21;
        y += 51;
        let last = y - 8;
        for (const f of d.functions.filter((f) => f.parent === m.id)) {
          const id = block(
            x + 46,
            y,
            325,
            35,
            "#ffffff",
            5,
            f.name,
            Math.min(21, Math.floor(300 / f.name.length)),
            "#243451",
          );
          line(x + 34, last, x + 46, y + 18, mid, id);
          last = y + 18;
          note(
            x + 375,
            y + 1,
            labels[Object.keys(status).indexOf(f.status)],
            52,
            20,
            status[f.status],
            650,
          );
          y += 39;
        }
        y += 12;
      }
      bottom = Math.max(y, bottom);
    }
    top = bottom + 32;
  }
  note(
    45,
    top,
    "核查口径    /    已验证限于所列页面目标或只读预览。未覆盖仅表示本次样本未定位。补充入口不计入行业项。",
    2200,
    23,
  );
  let H = top + 85;
  return xml
    ? `<mxfile host="app.diagrams.net"><diagram name="信息架构"><mxGraphModel pageWidth="${W}" pageHeight="${H}"><root><mxCell id="0"/><mxCell id="1" parent="0"/>${cells.join("")}</root></mxGraphModel></diagram></mxfile>`
    : `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif"><rect width="100%" height="100%" fill="#f6f8fb"/>${svg.join("")}</svg>`;
}
