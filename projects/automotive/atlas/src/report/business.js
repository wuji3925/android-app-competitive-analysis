// A reading layer on top of screen order. Group headings are editorial,
// while every detail row comes from the current sample's own evidence.
export function businessForest(m, add, roots) {
  const bound = m.batch === "r06";
  const observations = new Map(
    m.pages.flatMap((p) => p.visits.map((v) => [v.entryId, p])),
  );
  const observed = (i) => observations.get(m.batch + "-" + i);
  const home = (i) => m.pages.find((p) => p.root && p.slot === i);
  const groups = [
    [
      "社区内容与活动",
      [
        [
          "推荐",
          "recommend",
          [
            ["发布 · 消息 · 搜索", "顶部工具|搜索"],
            ["焦点图 · 快捷入口", "焦点图|快捷入口"],
            ["立即购车 · 官方公告", "快捷入口"],
            ["热门活动 · 智能助手", "快捷入口"],
            ...(bound
              ? []
              : [
                  ["积分购物 · 升级尝鲜", "快捷入口 · 左滑"],
                  ["置换补贴 · 车友社群", "快捷入口 · 左滑"],
                ]),
            [
              "车型筛选 · 图文推荐",
              "车型筛选|车型筛选 · 左滑|车型工具|推荐内容",
            ],
          ],
        ],
        [
          "动态",
          "updates",
          bound
            ? []
            : [
                ["最新 · 车型筛选", "动态筛选"],
                ["图文动态 · 视频", "动态内容"],
              ],
        ],
        [
          "广场",
          "square",
          [
            ["五大品牌专区", "品牌专区"],
            ["购车攻略", "品牌专区"],
            ["热门活动", "热门活动"],
            ["活动卡片 · 立即报名", "热门活动", "热门活动"],
            ...(bound
              ? [
                  ["热门话题", "热门话题"],
                  ["话题标签 · 参与人数", "热门话题", "热门话题"],
                  ["视频图集", "视频图集"],
                  ["视频封面 · 更多", "视频图集", "视频图集"],
                ]
              : []),
            ["线下活动 · 位置待核", "lead"],
          ],
        ],
      ],
    ],
    [
      "商品选购与适配",
      [
        [
          "逛商品",
          null,
          [
            ["推荐 · 双12 · 今日上新", "频道"],
            [
              bound ? "V8 专属 · Z7T 专属" : "V8 专属",
              bound ? "V8专属|Z7T专属" : "频道",
            ],
          ],
        ],
        [
          "找商品",
          null,
          [
            ["全部分类 · 商品搜索", "顶部工具"],
            ["新车必备 · 软件服务", 56],
            ["充电补能 · 车内舒适", 56],
            ["数码智能 · 户外出行", 56],
            ["影音娱乐 · 生活周边", 56],
          ],
        ],
        [
          "看商品",
          null,
          [
            ["商品卡片", "双12"],
            ["商品详情 · 价格与权益", 57],
            ["规格选择 · 适配车型", 57, "商品详情 · 价格与权益"],
            ...(bound
              ? [
                  ["安装流程 · 质保 · 产品参数", 57, "商品详情 · 价格与权益"],
                  ["软件订阅 · 切换车辆", 57, "商品详情 · 价格与权益"],
                ]
              : [["勘测 · 安装 · 退款说明", 57, "商品详情 · 价格与权益"]]),
            ["立即购买", 57, "商品详情 · 价格与权益"],
          ],
        ],
      ],
    ],
    bound
      ? [
          "车辆管理与用车",
          [
            [
              "车辆与状态",
              null,
              [
                ["车辆切换 · 车况", "顶部工具|车况"],
                ["刷新车辆 · 软件权益", "车辆信息"],
              ],
            ],
            [
              "快捷控制",
              null,
              [
                ["车锁 · 后备箱 · 车窗", "快捷控制"],
                ["闪灯鸣笛 · 远程启动", "快捷控制"],
                ["自定义控制", "控件编辑"],
              ],
            ],
            [
              "车辆服务",
              null,
              [
                ["空调 · 位置 · 电量", "车辆卡片"],
                ["温控 · 座椅 · 空气净化", 85, "空调 · 位置 · 电量"],
                ["预约充电 · 电池健康", 87, "空调 · 位置 · 电量"],
                ["数字车钥匙 · 泊车辅助", "车辆功能"],
                ["哨兵 · 智慧场景（M8 Max+）", "车辆功能|M8 Max+ · 下段"],
                ["一键备车 · 冷暖箱", "车辆功能"],
                ["预约备车 · 环境与预热", 96, "一键备车 · 冷暖箱"],
              ],
            ],
            [
              "车况与记录",
              null,
              [
                ["车辆状态 · 行车报告（M6）", "车况与记录"],
                ["状况 · 胎压 · 提醒", 98, "车辆状态 · 行车报告（M6）"],
                ["充电统计 · 软件版本（M6）", "车况与记录"],
                ["了解新车 · 充电 · 邀请", "其他入口"],
              ],
            ],
          ],
        ]
      : [
          "选车决策与转化",
          [
            [
              "看车",
              null,
              [
                ["品牌 · 车系切换", "品牌|享界车系|问界车系"],
                ["产品详情 · 车型亮点", "车型|享界 V8 亮点"],
              ],
            ],
            [
              "体验与定购",
              null,
              [
                ["预约试驾", "购车操作"],
                ["立即定购", "购车操作"],
                ["咨询购车顾问 · 购车权益", "下滑 · 问界 M8"],
              ],
            ],
            [
              "比较与决策",
              null,
              [
                ["在售版本 · 购车指南", "在售版本|问界购车指南"],
                ["车辆配置表 · 金融试算器", "购车工具"],
                ["版本参数 · 电池与续航", 72, "车辆配置表 · 金融试算器"],
                ["首付 · 期数 · 预计月供", 73, "车辆配置表 · 金融试算器"],
                ["购车攻略 · 置换服务", "购车工具"],
              ],
            ],
            [
              "门店",
              null,
              [
                ["查看门店 · 联系门店", "门店"],
                ["在展车型 · 试驾车型", 77, "查看门店 · 联系门店"],
                ["门店预约试驾", "门店"],
              ],
            ],
          ],
        ],
    [
      "补能与用车服务",
      [
        [
          "充电服务",
          null,
          [
            ["最近充电站 · 扫码充电", "充电服务"],
            ["查站 · 筛选 · 排序", 115, "最近充电站 · 扫码充电"],
            ["空闲桩 · 费用 · 停车", 119, "最近充电站 · 扫码充电"],
            ["最优站点 · 我的充电", "充电服务"],
            ["充电订单 · 支付账单", 126, "最优站点 · 我的充电"],
          ],
        ],
        ...(bound
          ? [
              [
                "维保服务",
                null,
                [
                  ["保养提醒 · 去预约", "维保服务"],
                  ["保养项目 · 到期时间", 111, "保养提醒 · 去预约"],
                  ["服务门店 · 导航", "服务门店"],
                ],
              ],
            ]
          : [["服务门店", null, [["门店卡片 · 导航", "服务门店"]]]]),
        [
          "更多服务",
          null,
          [
            ...(bound
              ? [
                  ["ETC 服务 · 预约服务", "更多服务"],
                  ["服务类型 · 地点", 112, "ETC 服务 · 预约服务"],
                  ["日期与时段", 113, "ETC 服务 · 预约服务"],
                ]
              : []),
            ["道路救援 · 车险", "更多服务"],
            ["预约试驾", "更多服务"],
            ["体验中心 · 智选购车", "更多服务"],
            ["金融试算器 · 我的家充桩", "更多服务"],
            [
              bound ? "置换服务 · 尊出行 · 软件" : "置换服务 · 尊出行",
              "更多服务",
            ],
            ["车主指南", "更多服务"],
          ],
        ],
      ],
    ],
    [
      "个人记录与权益",
      [
        [
          "资料与订单",
          null,
          [
            ["个人主页 · 发布 · 收藏", "个人资料"],
            ["我的车辆 · 我的订单", "车辆与订单"],
            bound
              ? ["被授权详情 · 授权管理", 177, "我的车辆 · 我的订单"]
              : ["绑定与添加车辆", 177, "我的车辆 · 我的订单"],
            ["购车 · 商品 · 服务等七类订单", 180, "我的车辆 · 我的订单"],
          ],
        ],
        [
          "记录与权益",
          null,
          [
            ["浏览记录 · 邀请好友", "账户与记录"],
            ["我的积分 · 我的家充桩", "账户与记录"],
            ["我的活动", "账户与记录"],
            ["报名活动 · 邀请活动 · 城市活动", 200, "我的活动"],
          ],
        ],
        [
          "试驾与用车",
          null,
          [
            ["预约试驾 · 我的预约", "试驾与用车"],
            [
              bound ? "试驾报告 · 分享海报" : "试驾报告 · 驾驶数据",
              204,
              "预约试驾 · 我的预约",
            ],
            ["新手考试 · 车屏互联", "试驾与用车"],
            ["车主权益 · 车主指南", "试驾与用车"],
            ["亮点功能 · 用户手册", bound ? 211 : 163, "车主权益 · 车主指南"],
          ],
        ],
        [
          "设置与支持",
          null,
          [
            ["设置 · 热线 · 意见反馈", "设置与支持"],
            ["账号安全 · 隐私 · 通知", 214, "设置 · 热线 · 意见反馈"],
            ["帮助中心 · 关于我们", "设置与支持"],
          ],
        ],
      ],
    ],
  ];
  groups.forEach(([task, sections], slot) => {
    const p = home(slot),
      root = add(null, m.tabNames[slot], { pid: p.id, slot, task });
    roots.push(root);
    for (const [title, key, entries] of sections) {
      const channel = m.channels.find((c) => c.id === key);
      const rows = channel?.rows || p.order;
      const part = add(root, title, {
        channel: key || undefined,
        reason: channel?.gap,
        topic: true,
        slot,
        rows: [],
        task,
      });
      if (channel?.gap)
        add(part, "缺选中画面", {
          slot,
          gap: true,
          topic: true,
          reason: channel.gap,
          rows: [],
        });
      for (const [caption, source, parent] of entries) {
        const note = source === "lead",
          other = typeof source === "number" ? observed(source) : null;
        const detail = note
          ? []
          : other
            ? [...other.order, ...other.review.supplement]
            : rows.filter((r) => source.split("|").includes(r.area));
        if (!note && !detail.length && !other?.areas.length)
          throw Error("Missing row " + m.batch + caption);
        const matched = detail.length
          ? detail
          : other?.areas.map((a) => ({
              pic: a.frame,
              area: a.name,
              items: a.labels.map((label) => ({ label })),
            })) || [];
        const container = parent
          ? part.children.find((n) => n.title === parent)
          : part;
        add(container, caption, {
          slot,
          topic: true,
          task,
          rows: matched,
          example: other?.id,
          reason: note
            ? channel.lead.gap
            : other && !other.level
              ? "已看到「" + other.title + "」，尚未录到从首页进入的完整操作。"
              : null,
          unlinked: !!other && !other.level,
          lead: note,
          gap: note,
        });
        if (!note)
          part.rows.push(...matched.filter((t) => !part.rows.includes(t)));
      }
    }
  });
}
