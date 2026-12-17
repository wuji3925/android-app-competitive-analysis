import React, { useLayoutEffect, useRef } from "react";
import { X } from "lucide-react";

// Each item describes a separate observation. No adjacency here creates a route.
function events(m) {
  const bound = m.batch === "r06";
  return [
    [
      "推荐 · 内容分发",
      bound
        ? "快捷入口有「热门活动」，未录到这一次点击的落点。"
        : "「热门活动」进入本周热门活动，列表里有官方内容。点双12文章后能看到活动时间和奖励。",
      bound ? "E1711" : "E80、E81、E82",
    ],
    [
      "广场 · 发现和报名",
      "热门活动卡片展示日期、报名人数和「立即报名」。右侧有「更多」。没有记录报名完成。",
      bound ? "E1733" : "E72",
    ],
    ...(bound
      ? [
          [
            "活动详情 · 参与条件",
            "可见报名时间、奖品、活动商品和报名按钮。没有录到从广场进入该详情的操作。",
            "E1750、E1751",
          ],
        ]
      : []),
    [
      "线下活动 · 位置待核",
      "用户补充广场包含线下活动。积分规则提到线下活动，尚缺广场内的区块标题、与热门活动的相对位置、点击及返回画面。",
      bound ? "积分规则 E1677" : "积分规则 E425、E426",
    ],
    [
      "我的活动 · 参与记录",
      bound
        ? "报名活动列出记录，报名详情包含场次和人数。邀请活动有推荐官计划，城市活动为空。需补从首页进入的操作。"
        : "从我的首页进入我的活动，可见报名活动、邀请活动和城市活动三个分栏。仅拍到报名活动选中画面。",
      bound ? "E1660、E1662、E1665、E1666" : "E97、E98、E99",
    ],
    [
      "我的积分 · 参与激励",
      bound
        ? "积分规则提到线上和线下活动。具体活动是否发放积分尚未验证。"
        : "线下活动的积分获取规则及使用有效期以线下门店活动规则为准。没有本次报名产生积分的记录。",
      bound ? "E1677" : "E425、E426",
    ],
  ];
}
export function BusinessDetail({ m, topic, path, close, page }) {
  const ref = useRef();
  useLayoutEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);
  const activity =
    m.batch !== "r04" &&
    (/活动|报名/.test(topic.title) || topic.title === "广场");
  const bound = m.batch === "r06";
  const references = {
    车辆服务: [85, 86, 87, 88, 95, 96],
    "空调 · 位置 · 电量": [85, 86, 87],
    车况与记录: [98, 99, 100, 101],
    "了解新车 · 充电 · 邀请": [103, 104, 108],
    "数字车钥匙 · 泊车辅助": [88, 89, 90],
    维保服务: [111, 112, 113, 114],
    "ETC 服务 · 预约服务": [112, 113, 114],
    日期与时段: [112, 113, 114],
    充电服务: [115, 119, 126, 132, 138],
    找商品: [56, 61],
    看商品: [57],
    资料与订单: [177, 180, 181, 183, 188, 189],
    "我的车辆 · 我的订单": [177, 180],
    试驾与用车: [202, 204, 206, 210, 211],
    设置与支持: [214, 215, 216, 220, 226, 230, 236],
    推荐: [2, 4, 6],
    比较与决策: [71, 72, 73],
    更多服务: [145, 148, 150, 151, 156, 157, 163],
    预约试驾: [145],
    门店: [77],
  };
  const related =
    bound && path.some((t) => t.title === "热门话题")
      ? [17, 18]
      : bound && path.some((t) => t.title === "视频图集")
        ? [19, 20]
        : activity
          ? bound
            ? [5, 200, 201, 196]
            : [4, 5, 200, 196]
          : m.batch === "r04"
            ? []
            : references[topic.title] || [];
  const examples = related
    .map((i) =>
      m.pages.find((p) =>
        p.visits.some((v) => v.entryId === m.batch + "-" + i),
      ),
    )
    .filter((p) => p && p.id !== topic.example);
  const businessNotes = {
    "哨兵 · 智慧场景（M8 Max+）":
      "M8 Max+ 的智慧场景位于哨兵模式与一键备车之间（E1399、E2357）。M6 和 M8 Ultra 的同一区域没有显示该项。E2361 仅见协议提示，未确认打开来源。",
    车况与记录:
      "M6 的下段有车辆状态、行车报告、充电统计和车辆软件版本（E1367）。两辆被授权的 M8 在车辆状态之后直接显示底部卡片（E1391、E1399）。车型和权限同时变化，无法归因于单一因素。",
    维保服务:
      "首页的保养提醒与预约入口均可见。实际只录到预约服务内的选时间和填联系人，尚缺从首页进入的操作。",
    车辆服务:
      "车内环境、充电和钥匙各有独立设置。遥控泊车要求开通数字车钥匙，泊车代驾另有身份验证。车辆离线，未执行车控。",

    "了解新车 · 充电 · 邀请":
      "车主视图保留新车入口。同批有智选购车、参数和选配页面，尚缺从了解新车进入的连续操作。",
    资料与订单: bound
      ? "自有车辆能看到授权管理，被授权车辆展示授权范围。订单按七种业务分类，充电订单有费用和开票入口。"
      : "车辆列表显示添加入口。订单按七种业务分类，购车订单可查历史，精选订单可查退换与退款。",
    广场:
      "品牌专区和购车攻略帮助选车，活动卡片提供报名入口。" +
      (bound
        ? "下滑还能按话题看讨论、按车型看图集。"
        : "本批只拍到活动卡片附近，更下方的结构待补。"),
    找商品:
      "分类适合按场景找用品，商品搜索适合已有明确目标的用户。商品能否用于当前车辆还要核对详情里的适配车型。",
    看商品:
      "商品页展示价格、权益和车型适配。立即购买只证明有购买入口，未验证订单生成。",
    快捷控制: "车锁等操作和自定义控制分开记录。按钮可见不能证明车辆执行成功。",
    试驾与用车:
      "这里的预约试驾通往个人预约记录。查看已有预约和发起试驾是两个不同的任务。",
    充电服务:
      "找站和扫码服务于本次充电，订单与账单用于事后核对。未采到完成充电或支付。",
    更多服务: bound
      ? "预约服务和预约试驾分列。前者和维保预约是否共用流程、后者能否打开试驾表单，都需要同一账号补录。"
      : "购车和服务共用预约试驾页。T24、T62 记录进入，T25、T63 分别返回原栏。",
    预约试驾: bound
      ? "本批只看到服务页入口，未确认点击后的页面。"
      : "购车和服务共用同一张试驾表单。T24 从购车进入，T25 返回购车。T62 从服务进入，T63 返回服务。",
    热门话题:
      "广场展示话题和参与人数。同批话题详情可切换最新和最热，帖子详情提供评论、点赞与收藏。各页之间的跳转待核。",
    视频图集:
      "广场可见视频封面。图集页有车型切换以及视频、外观和内饰分区。未录到从广场进入的操作。",
  };
  const rows = topic.rows || [];
  const targets = [
    ...new Set(
      rows.flatMap((r) => r.items.map((a) => a.target).filter(Boolean)),
    ),
  ];
  const label = (id) => m.pages.find((p) => p.id === id)?.title;
  return (
    <dialog
      className="pageRecord bizDetail"
      ref={ref}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
    >
      <article>
        <button className="close" aria-label="关闭区块详情" onClick={close}>
          <X size={18} />
        </button>
        <small>
          {m.name}　/　
          {path
            .slice(0, -1)
            .map((t) => t.title)
            .join(" / ")}
        </small>
        <h2>{topic.title}</h2>
        {businessNotes[topic.title] && m.batch !== "r04" && (
          <p className="businessNote">{businessNotes[topic.title]}</p>
        )}
        {topic.reason && (
          <p className="notePending">
            {topic.lead && "用户补充 · "}
            {topic.reason}
          </p>
        )}
        {!!rows.length && (
          <>
            <h3>页面中的内容</h3>
            {rows.map((r, i) => (
              <div className="proofLine" key={i}>
                <strong>{r.area}</strong>
                <span>{r.items.map((it) => it.label).join("、")}</span>
                <small>{r.pic}</small>
              </div>
            ))}
          </>
        )}
        {topic.example && (
          <>
            <h3>同批页面记录</h3>
            <div className="pagePills">
              <button onClick={() => page(topic.example)}>
                {label(topic.example)}
              </button>
            </div>
            <small>仅核对本页内容，首页来源以对应实录为准。</small>
          </>
        )}
        {targets.length > 0 && (
          <>
            <h3>该区块录到的落点</h3>
            <div className="pagePills">
              {targets.map((id) => (
                <button key={id} onClick={() => page(id)}>
                  {label(id)}
                </button>
              ))}
            </div>
          </>
        )}
        {!!examples.length && (
          <>
            <h3>可核对的同批页面</h3>
            <div className="pagePills">
              {examples.map((p) => (
                <button key={p.id} onClick={() => page(p.id)}>
                  {p.title} · {p.anchor}
                </button>
              ))}
            </div>
            <small>点击查看各页的独立记录。并列显示不代表相互直达。</small>
          </>
        )}
        {activity && (
          <>
            <h3>活动如何分布在不同页面</h3>
            <p>
              推荐承载内容，广场展示参与机会，我的活动管理个人记录。以下按业务归纳，各处证据独立。
            </p>
            <div className="activityList">
              {events(m).map(([title, body, frames]) => (
                <section key={title}>
                  <b>{title}</b>
                  <p>{body}</p>
                  <small>{frames}</small>
                </section>
              ))}
            </div>
            <p>
              <strong>核对重点</strong>
              　要判断用户报名后能否回查同一场活动，还需核对活动名称、场次和个人记录。城市活动空态不能证明广场没有线下活动。
            </p>
          </>
        )}
        <small>
          Android 3.0.4.260 · {m.batch} ·
          仅展示本批可见内容与证据，分组不增加独立页面。
        </small>
      </article>
    </dialog>
  );
}
