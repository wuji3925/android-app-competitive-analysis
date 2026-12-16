// The frozen entry ledger is input, not the page hierarchy. Each sample is projected independently.
import assert from "node:assert/strict";

// Manually transcribed areas. A label seen on screen has no destination or parent edge.
const areas = {
  r03: {
    0: [
      [1, "频道", "推荐 动态 广场"],
      [1, "快捷入口", "立即购车 官方公告 热门活动 智能助手"],
      [75, "更多快捷入口", "积分购物 升级尝鲜 置换补贴 车友社群"],
      [1, "工具", "搜索 发布 消息"],
    ],
    55: [
      [2, "频道", "推荐 双12 今日上新 V8专属"],
      [2, "工具", "分类 搜索"],
    ],
    64: [
      [3, "选车", "品牌 车系 产品详情"],
      [3, "行动", "预约试驾 立即定购"],
      [331, "购车工具", "车辆配置表 金融试算器 购车攻略 置换服务"],
      [331, "门店", "更多 预约试驾"],
    ],
    110: [
      [17, "充电服务", "扫码充电 最优站点 我的充电"],
      [17, "服务门店", "更多"],
      [
        189,
        "更多服务",
        "道路救援 车险 预约试驾 体验中心 智选购车 金融试算器 我的家充桩 置换服务 尊出行 车主指南",
      ],
    ],
    170: [
      [5, "个人资料", "发布 收藏 关注 粉丝"],
      [
        5,
        "账户与记录",
        "我的车辆 我的订单 浏览记录 邀请好友 我的积分 我的家充桩 我的活动 预约试驾",
      ],
      [142, "用车", "新手考试 车屏互联 车主权益 车主指南"],
      [142, "支持", "设置 服务热线 意见反馈 帮助中心 关于我们"],
    ],
    202: [[14, "页内分栏", "我的预约 试驾报告"]],
    214: [
      [
        165,
        "设置项",
        "手机认证 安全管理 隐私管理 通知设置 收货地址 语言设置 视频设置 车辆管理 检查更新 服务管理 资质与规则",
      ],
    ],
    180: [
      [
        94,
        "订单分类",
        "精选订单 软件订单 购车订单 服务订单 维保订单 充电订单 占位订单",
      ],
    ],
    163: [[571, "新手入门", "首次用车，快速上手 中控屏基础操作"]],
  },
  r06: {
    0: [
      [1711, "频道", "推荐 动态 广场"],
      [1711, "快捷入口", "立即购车 官方公告 热门活动 智能助手"],
      [1711, "工具", "搜索 发布 消息"],
    ],
    55: [
      [1765, "频道", "推荐 双12 今日上新 V8专属"],
      [1765, "工具", "分类 搜索"],
    ],
    80: [
      [
        1365,
        "车况与控制",
        "车辆切换 充电服务 车锁 后备箱 车窗 闪灯鸣笛 远程启动",
      ],
      [1483, "车辆卡片", "空调 位置 电量"],
      [
        1483,
        "车辆功能",
        "数字车钥匙 遥控泊车辅助 泊车代驾辅助 哨兵模式 一键备车 冷暖箱",
      ],
      [1897, "车况与记录", "车辆状态 行车报告 充电统计 车辆软件版本"],
      [1897, "其他入口", "了解新车 立即充电 邀请好友"],
    ],
    110: [
      [1404, "充电服务", "扫码充电 最优站点 我的充电"],
      [1404, "维保服务", "更多 去预约"],
      [
        1794,
        "更多服务",
        "ETC服务 预约服务 道路救援 车险 预约试驾 体验中心 智选购车 金融试算器 我的家充桩 置换服务 尊出行 软件 车主指南",
      ],
    ],
    170: [
      [1544, "个人资料", "发布 收藏 关注 粉丝"],
      [
        1544,
        "账户与记录",
        "我的车辆 我的订单 浏览记录 邀请好友 我的积分 我的家充桩 我的活动",
      ],
      [1545, "用车与试驾", "预约试驾 新手考试 车屏互联 车主权益 车主指南"],
      [1545, "支持", "设置 服务热线 意见反馈 帮助中心 关于我们"],
    ],
    98: [[1371, "页内分栏", "状况 胎压 提醒"]],
    99: [[1374, "统计周期", "周报 月报"]],
    95: [[2281, "计划", "立即备车 新建预约备车"]],
    103: [[1900, "选车", "品牌 车系 产品详情 预约试驾 立即定购"]],
    112: [[1498, "服务类型", "保养 机电 钣喷 美容"]],
    126: [
      [2387, "充电", "充电地图 即插即充 我的家充桩 充电指南"],
      [
        2387,
        "订单和服务",
        "充电订单 占位订单 支付账单 家充记录 支付设置 停车减免 申请发票 通知设置",
      ],
    ],
    180: [
      [
        1437,
        "订单分类",
        "精选订单 软件订单 购车订单 服务订单 维保订单 充电订单 占位订单",
      ],
    ],
    200: [[1660, "页内分栏", "报名活动 邀请活动 城市活动"]],
    202: [[1548, "页内分栏", "我的预约 试驾报告"]],
    214: [
      [
        1627,
        "设置项",
        "手机认证 安全管理 隐私管理 通知设置 收货地址 语言设置 视频设置 车辆管理 检查更新 服务管理 资质与规则",
      ],
    ],
    172: [[1649, "隐私选项", "关注与粉丝列表 黑名单 内容推荐服务"]],
    236: [
      [
        1630,
        "协议和信息",
        "应用协议 第三方共享信息清单 第三方SDK列表 收集个人信息清单",
      ],
    ],
    230: [
      [1636, "常见问题", "购车指南 交付指南 车主权益 华为家充桩 APP玩转指引"],
    ],
  },
  r04: {
    64: [[941, "选车", "品牌 车系 产品详情 预约试驾 立即定购"]],
    69: [[954, "选配步骤", "车型 电池 外观 内饰 轮毂"]],
  },
};
// Same-frame context only. These mappings never supply the action that opened an overlay.
const hosts = {
  r06: {
    31: 0,
    58: 57,
    59: 57,
    81: 80,
    82: 80,
    83: 80,
    84: 80,
    91: 80,
    92: 80,
    100: 99,
    109: 108,
    140: 110,
    142: 110,
    146: 145,
    147: 145,
    155: 151,
    159: 160,
    203: 202,
    205: 204,
    209: 170,
    224: 214,
  },
  r03: { 129: 128 },
  r04: { 28: 25, 58: 57, 60: 57, 67: 66, 70: 69 },
};
const revisions = {
  r03: [
    [
      167,
      "资质与规则",
      214,
      "T167",
      "T168",
      "设置列表有同名项，落点可见标题和证照正文。",
    ],
    [
      573,
      "中控屏基础操作",
      163,
      "T573",
      "T574",
      "视频仍在加载，标题、返回栏与操作说明正文已经显示。媒体播放未验证。",
    ],
  ],
  r06: [
    [1932, "车型服务目录"],
    [1935, "智界服务支持"],
    [1939, "鸿蒙智行官网"],
    [1946, "3D 看车"],
  ],
  r04: [[871, "问界新 M7 专题"]],
};
const isolated = {
  r03: [],
  r06: [
    [1546, "切页过渡"],
    [1550, "报告过渡"],
    [2078, "空白"],
    [2085, "仅见订单详情标题"],
    [2126, "加载中"],
  ],
  r04: [],
};
const otherStates = {
  r03: [],
  r06: [
    [1834, 151, "计算结果"],
    [1888, 148, "门店类型"],
    [1941, "gallery-1935", "官网菜单"],
  ],
  r04: [],
};
export function buildPages(db, batch, b) {
  const frames = new Map(
    db.evidence
      .filter(
        (e) =>
          /^E\d+$/.test(e.id) &&
          e.aliases.some((a) => a.includes("/" + batch + "/screens/")) &&
          !(
            batch === "r04" &&
            e.aliases.some((a) => a.includes("/r03/screens/"))
          ),
      )
      .map((e) => [e.id, e]),
  );
  const states = new Map(db.states.map((n) => [n.id, n]));
  const frame = (id) => {
    const e = frames.get(typeof id === "number" ? "E" + id : id);
    assert(
      e && e.platform === "Android" && e.version === db.app.version,
      String(id),
    );
    return e;
  };
  const operation = (id, back) => {
    const t = db.edges.find((t) => t.id === id && t.revision === batch);
    assert(t);
    const [before, after] = t.evidence.map((i) => frame(i).state);
    assert(t.source === before && t.target === after);
    return { id, before, after, action: t.action, frames: t.evidence, back };
  };
  const code = (n) => batch + "-" + n;
  const rows = b.rows.map((n) => ({ ...n }));
  const byEntry = new Map(rows.map((r) => [r.entryId, r]));
  const row = (n) => byEntry.get(code(n));
  const pages = new Map(),
    raw = new Map(),
    unassigned = [],
    excluded = [],
    missing = [];
  if (batch === "r03") {
    Object.assign(row(35), {
      page: true,
      pageId: frame(283).screen,
      label: "官方运营会话",
      kind: "页面",
      review:
        "消息列表进入独立会话，有返回栏和消息正文。原记录标为浮层，保留原入口编号。",
    });
    Object.assign(row(177), {
      frame: "E100",
      stateId: "S100",
      review: "E96 仍在查询。E100 出现无车辆空态与添加车辆按钮。",
    });
    Object.assign(row(129), {
      parentId: code(128),
      events: [operation("T234")],
      review: "按返回后出现提示框。没有离开当前页。",
    });
    row(144).review =
      "E190 底部选中购车。该操作抵达已有首页，不能据此确认车险页面。";
  }
  for (const [id, label, parent, forward, back, review] of revisions[batch]) {
    const e = frame(id),
      from = row(parent),
      entryId = code("gallery-" + id);
    const events = from
      ? [operation(forward), operation(back, from.label)]
      : [];
    if (from) {
      assert(frame(events[0].frames[0]).screen === frame(from.frame).screen);
      assert(
        events[0].frames[1] === e.id &&
          events[1].frames[0] === e.id &&
          frame(events[1].frames[1]).screen === frame(from.frame).screen,
      );
    }
    const rec = {
      entryId,
      label,
      page: true,
      pageId: e.screen,
      frame: e.id,
      stateId: e.state,
      events,
      parentId: from?.entryId,
      slot: from?.slot,
      traced: !!from,
      trigger: from ? label : null,
      kind: [1935, 1939, 1946].includes(id) ? "网页" : "页面",
      review: review || "图库中可见，未录到来源。",
    };
    rows.push(rec);
    byEntry.set(entryId, rec);
  }
  const tabNames = b.rows.slice(0, 5).map((x) => x.label);
  function bind(id, item) {
    const key = frame(id).screen;
    assert(!raw.has(key) || raw.get(key) === item, id);
    raw.set(key, item);
  }
  for (const n of rows.filter((n) => n.page)) {
    const id = n.pageId;
    const title = n.root ? n.label + "首页" : n.label;
    const p = pages.get(id) || {
      id,
      title,
      kind: n.kind,
      root: !!n.root,
      frames: [],
      areas: [],
      states: [],
      visits: [],
      children: [],
    };
    pages.set(id, p);
    bind(n.frame, p);
    p.visits.push(n);
  }
  const pageOf = (n) => pages.get(n?.pageId);
  for (const [i, list] of Object.entries(areas[batch])) {
    const p = pageOf(row(i));
    assert(p, i);
    for (const [pic, name, labels] of list) {
      assert.equal(raw.get(frame(pic).screen)?.id, p.id, String(pic));
      p.areas.push({ frame: "E" + pic, name, labels: labels.split(" ") });
    }
  }
  function state(n, host) {
    const p = pageOf(host);
    const item = { ...n, frames: [] };
    (p ? p.states : unassigned).push(item);
    const key = frame(n.frame).screen;
    if (raw.has(key)) {
      assert(raw.get(key) === p || raw.get(key).label === n.label);
      item.frames = [n.frame];
    } else bind(n.frame, item);
  }
  for (const n of rows.filter((r) => !r.page)) {
    if (!n.frame) {
      missing.push(n);
      continue;
    }
    const parent = byEntry.get(n.parentId);
    state(n, parent || row(hosts[batch][n.entryId.slice(4)]));
  }
  for (const [id, host, label] of otherStates[batch])
    state(
      {
        entryId: code("gallery-" + id),
        label,
        kind: "浮层",
        frame: "E" + id,
        stateId: frame(id).state,
        events: [],
      },
      row(host),
    );
  for (const [id, label] of isolated[batch]) {
    const item = { label, frames: [] };
    bind(id, item);
    excluded.push(item);
  }
  for (const f of frames.values()) {
    if (["E4", "E655", "E96", "E141", "E173"].includes(f.id)) {
      excluded.push({ label: "加载或未稳定", frames: [f.id] });
      continue;
    }
    const t = raw.get(f.screen);
    assert(t, batch + " unmapped " + f.id);
    t.frames.push(f.id);
  }
  const all = [...pages.values()];
  const chain = (n) => {
    const hops = [],
      seen = new Set();
    for (let a = n; a; a = byEntry.get(a.parentId)) {
      assert(!seen.has(a));
      seen.add(a);
      hops.unshift(a);
    }
    return hops;
  };
  for (const p of all) {
    for (const v of p.visits) {
      const hops = chain(v);
      v.trail = hops.map((a) => a.label);
      v.via = hops
        .slice(-2, -1)
        .filter((a) => !a.page)
        .map((a) => a.label);
      const ancestors = hops.filter((a) => a.page).slice(0, -1);
      const from = ancestors.at(-1);
      v.from = from?.pageId;
      v.level = v.traced ? ancestors.length + 1 : null;
      if (from) {
        assert(v.events.length && v.from !== p.id);
        assert.equal(
          frame(v.events[0].frames[0]).screen,
          frame(byEntry.get(v.parentId).frame).screen,
          v.entryId,
        );
        const source = pageOf(from);
        if (!source.children.includes(p.id)) source.children.push(p.id);
      }
    }
    // The full subtree stays with the observed visit that has the most downstream coverage.
    const weight = (v) =>
      rows.filter((n) => n.page && n.parentId === v.entryId).length;
    const primary = [...p.visits].sort(
      (a, b) =>
        Number(!!b.root) - Number(!!a.root) ||
        Number(b.traced) - Number(a.traced) ||
        weight(b) - weight(a) ||
        (a.level || 0) - (b.level || 0),
    )[0];
    p.primary = primary.entryId;
    p.level = primary.level;
    p.parent = primary.from;
    p.slot = primary.traced ? primary.slot : null;
    p.anchor = primary.frame;
    p.group = states.get(frame(p.anchor).state).group;
  }
  const lookup = new Map(all.map((p) => [p.id, p]));
  for (const p of all)
    if (p.parent && p.level)
      assert(lookup.get(p.parent).level + 1 === p.level, p.title);
  return {
    batch,
    name: b.name,
    tabNames,
    pages: all,
    missing,
    unassigned,
    excluded,
    frameCount: frames.size,
  };
}

export function pageIndex(books) {
  return Object.values(books).flatMap((m) =>
    m.pages.map((p) => ({
      batch: m.batch,
      id: p.id,
      page: p.title,
      kind: p.kind,
      level: p.level || "未定",
      anchor: p.anchor,
      frames: p.frames.join(" "),
      parent:
        m.pages.find((t) => t.id === p.parent)?.title ||
        (p.root ? "底部导航" : "来源未录"),
      children: p.children
        .map((id) => m.pages.find((t) => t.id === id).title)
        .join("、"),
      visits: p.visits.map((v) => v.entryId).join(" "),
      paths: p.visits
        .map(
          (v) =>
            (v.traced ? "" : v.from ? "仅中段 · " : "未录来源 · ") +
            v.trail.join(" / "),
        )
        .join(" ｜ "),
      events: p.visits.flatMap((v) => v.events.map((t) => t.id)).join(" "),
      states: p.states.map((t) => t.label + " " + t.frame).join("、"),
      areas: p.areas
        .map((a) => a.name + " " + a.frame + " · " + a.labels.join("、"))
        .join(" ｜ "),
      notes: p.visits
        .map((v) => v.review)
        .filter(Boolean)
        .join(" "),
    })),
  );
}
export const pageFields = {
  batch: "样本",
  id: "pageId",
  page: "页面",
  kind: "类型",
  level: "主展示层级",
  parent: "主展示上级",
  children: "已录目标页面",
  visits: "入口或观察编号",
  paths: "全部观察路径（含页内动作）",
  areas: "页内可见区块（不证明跳转）",
  states: "页内切换与浮层",
  anchor: "复核图",
  frames: "同屏索引",
  events: "操作记录（含返回）",
  notes: "复核说明",
};
