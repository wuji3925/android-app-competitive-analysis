// Only archived event pairs can establish a jump. The old outline supplies candidate labels and parents.
export function compileRoutes(db, outline) {
  const [ev, ss, ps, edges] = ["evidence", "states", "screens", "edges"].map(
    (k) => Object.fromEntries(db[k].map((x) => [x.id, x])),
  );
  const scopes = {};
  for (const batch of ["r06", "r03", "r04"]) {
    const bound = batch === "r06",
      role = bound ? "已绑车 · 离线" : "已登录未绑车",
      tabs = ["发现", "精选", bound ? "爱车" : "购车", "服务", "我的"];
    const eligible = (e) =>
      e?.platform === "Android" &&
      e.version === db.app.version &&
      e.role === role &&
      /^E\d+$/.test(e.id) &&
      e.aliases.some((a) =>
        a.includes("/" + db.app.batch + "/" + batch + "/screens/"),
      ) &&
      (batch !== "r04" || !e.aliases.some((a) => a.includes("/r03/screens/")));
    const available = Object.values(ev).filter(eligible);
    const transient = (i) =>
      /空白帧|骨架加载|加载过渡|媒体加载中|正在加载|仅标题/.test(
        ss[ev[i].state].state,
      ) || ps[ev[i].screen].kind === "过渡帧";
    const valid = Object.values(edges).filter(
      (t) =>
        t.revision === batch &&
        t.condition === role &&
        t.evidence.every((i) => eligible(ev[i])),
    );
    const tab = (i) => ss[ev[i].state].tab,
      screen = (i) => ev[i].screen;
    const items = [],
      index = new Map();
    const cover = bound
      ? [1711, 1765, 1365, 1404, 1544]
      : batch === "r03"
        ? [1, 2, 3, 17, 5]
        : [null, null, 941, null, null];
    const rootIds = [0, 55, bound ? 80 : 64, 110, 170];
    const id = (n) => batch + "-" + n;
    function put(n, parent, pic, steps = [], opt = {}) {
      const home = n.root;
      const raw = pic && screen(pic);
      const kind =
        opt.kind ||
        (!raw
          ? "待补"
          : home
            ? "首页"
            : ps[raw].kind === "页面" || ps[raw].kind === "网页"
              ? ps[raw].kind
              : "浮层");
      const alias = new Map([
        [screen("E1547"), screen("E14")],
        ...[1, 2, 4, 5].map((i, k) => [
          screen("E" + [1711, 1765, 1404, 1544][k]),
          screen("E" + i),
        ]),
      ]);
      const pageId =
        opt.pageId ||
        alias.get(raw) ||
        (kind === "浮层" ? parent?.pageId || null : raw || null);
      const code = id(n.id) + (opt.suffix || "");
      const label = home ? tabs[n.col] : n.label;
      const jumps = steps.map((k) => edges[k]);
      const status = !pic
        ? "待补"
        : home
          ? "首页可见"
          : steps.length
            ? "实录"
            : "归属待核";
      const entry = {
        entryId: code,
        parentId: parent?.entryId || null,
        slot: n.col,
        label,
        kind,
        pageId,
        stateId: pic ? ev[pic].state : null,
        sourcePageId: parent?.pageId || null,
        sourceStateId: jumps[0]?.source || null,
        trigger:
          opt.trigger || (home ? label : jumps[0]?.action || n.note || label),
        action: home
          ? "切换底部 Tab"
          : !steps.length
            ? "触发待核"
            : opt.action || "点击",
        status,
        batch,
        role,
        version: db.app.version,
        platform: "Android",
        steps,
        frames: [
          ...new Set([
            ...jumps.flatMap((t) => t.evidence),
            ...(pic ? [pic] : []),
          ]),
        ],
        returns: [],
        raw,
      };
      items.push(entry);
      if (!index.has(n.id)) index.set(n.id, entry);
      return entry;
    }
    rootIds.forEach((r, col) => {
      const i = cover[col] ? "E" + cover[col] : null;
      if (i && (!eligible(ev[i]) || tab(i) !== tabs[col]))
        throw Error("首页样本不一致 " + i);
      const v = put(outline[r], null, i);
      // Approved UI vocabulary, checked against this exact home state.
      const terms = [
        ["推荐", "动态", "广场", "搜索", "消息"],
        ["分类", "搜索", "今日上新", "更多"],
        bound
          ? ["车辆切换", "车锁", "空调", "位置"]
          : ["品牌", "车系", "产品详情", "预约试驾"],
        ["扫码充电", "最优站点", "我的充电", "服务门店"],
        ["我的车辆", "我的订单", "我的积分", "预约试驾"],
      ][col];
      v.controls = i
        ? terms.filter((word) => ss[v.stateId].controls.includes(word))
        : [];
    });
    const bySlot = (n, i) => tab(i) === tabs[n.col] && eligible(ev[i]);
    for (const n of outline) {
      if (
        n.root ||
        n.kind === "过渡" ||
        (n.col === 2 && n.section !== (bound ? "绑车 · 爱车" : "未绑车 · 购车"))
      )
        continue;
      let p = index.get(n.parent);
      if (bound && n.id >= 202 && n.id <= 205) {
        // T1548 changes the segment inside the same page. Loading frames are evidence only.
        if (n.id === 202)
          put(n, p, "E1547", ["T1546", "T1547"], { trigger: "预约试驾" });
        if (n.id === 203)
          put(n, p, "E1548", ["T1548"], {
            kind: "页内",
            pageId: p.pageId,
            trigger: "试驾报告",
            action: "切换页签",
          });
        if (n.id === 204) {
          const v = put(n, p, "E1551", ["T1550", "T1551"], {
            trigger: "报告条目",
          });
          v.frames.push("E1553");
        }
        if (n.id === 205)
          put(n, p, "E1559", ["T1558", "T1559"], {
            kind: "浮层",
            pageId: p.pageId,
            trigger: "分享试驾报告",
          });
        continue;
      }
      const links = n.links
        .map((k) => edges[k])
        .filter(
          (t) =>
            valid.includes(t) &&
            t.direction === "前往" &&
            p?.raw === screen(t.evidence[0]) &&
            tab(t.evidence[0]) === tabs[n.col] &&
            n.pages.includes(screen(t.evidence[1])) &&
            !/等候|加载|空白|等待|上滑|下滑/.test(t.action) &&
            !transient(t.evidence[1]),
        );
      const special = bound ? { 113: "T1499", 114: "T1503" }[n.id] : null;
      if (
        special &&
        valid.includes(edges[special]) &&
        screen(edges[special].evidence[0]) === p?.raw
      )
        links.push(edges[special]);
      if (links.length) {
        const group = new Map();
        for (const t of links) {
          const trigger = special ? n.note : t.action;
          if (!group.has(trigger)) group.set(trigger, []);
          group.get(trigger).push(t);
        }
        let seq = 0;
        for (const [trigger, records] of group) {
          const t = records[0],
            pic = t.evidence[1];
          const opt = { trigger, suffix: seq++ ? "-" + t.id : "" };
          if ([15, 16, 203].includes(n.id)) {
            opt.kind = "页内";
            opt.pageId = p.pageId;
            opt.action = "切换页签";
          }
          const v = put(n, p, pic, [t.id], opt);
          v.repeats = records.slice(1).map((r) => r.id);
          v.frames.push(...records.slice(1).flatMap((t) => t.evidence));
        }
        continue;
      }
      // A single frame shows the destination, never the parent. No fallback to another slot.
      const candidates = [
        ...n.anchors,
        ...n.pages.flatMap((k) => ps[k].evidence),
      ];
      const pic = candidates.find(
        (i) =>
          bySlot(n, i) &&
          !["过渡帧", "待核"].includes(ps[screen(i)].kind) &&
          !transient(i),
      );
      if (!pic) continue;
      if (
        items.some(
          (t) =>
            t.slot === n.col &&
            t.raw === screen(pic) &&
            t.label === n.label &&
            t.stateId === ev[pic].state,
        )
      )
        continue;
      const v = put(n, null, pic, [], {
        trigger: [66, 145].includes(n.id) ? "预约试驾" : n.note || n.label,
      });
      if ([15, 16, 203].includes(n.id)) {
        v.kind = "页内";
        v.pageId = p?.pageId || null;
      }
    }
    // Follow only observed within-page events from a known arrival to a return, never reverse a directory edge.
    for (const v of items) {
      if (!v.stateId || v.status !== "实录") continue;
      const seen = new Set([
        v.stateId,
        ...(v.repeats || []).map((k) => edges[k].target),
      ]);
      for (const s of seen)
        for (const t of valid.filter((t) => t.source === s)) {
          if (t.direction === "页内" && screen(t.evidence[1]) === v.raw)
            seen.add(t.target);
          if (t.direction === "返回") {
            const target = screen(t.evidence[1]);
            v.returns.push({
              id: t.id,
              label: ps[target].name,
              pageId: target,
              stateId: t.target,
              frames: t.evidence,
            });
          }
        }
    }
    // Cross-module samples without a recorded origin stay outside the tab tree.
    const global = available
      .filter((e) => ss[e.state].tab === "跨模块")
      .map((e) => ({
        label: ps[e.screen].name,
        stateId: e.state,
        pageId: e.screen,
        frame: e.id,
      }));
    for (const v of items) {
      if (
        !v.frames.every((i) => eligible(ev[i])) ||
        !v.steps.every((k) => valid.includes(edges[k]))
      )
        throw Error(v.entryId);
      delete v.raw;
    }
    const excluded = available
      .filter(
        (e) => transient(e.id) && !items.some((v) => v.frames.includes(e.id)),
      )
      .map((e) => e.state);
    scopes[batch] = { batch, role, items, global, excluded };
  }
  return scopes;
}
