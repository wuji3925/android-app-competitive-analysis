"""仅用于检索的推定归属，与研究证据分离。"""

import re


def classify(db):
    groups = [
        ("drive", "试驾"),
        ("smart", "OTA|升级|智驾|ADS|车道|车屏|软件|行车|考试|驾驶"),
        ("mall", "精选|权益|商品|商城|售后与退款|积分|规格|分类|好物"),
        ("energy", "充电|停车|自驾|家充|出行|导航|目的地|站点|占位|ETC|账单"),
        (
            "service",
            "保养|维保|服务订单|预约服务|救援|手册|指南|反馈|帮助|质保|车管家|服务门店",
        ),
        ("deliver", "订单|支付|交付|保险|开票|合同|提车"),
        (
            "car",
            "车辆状态|车窗|后备|空调|轮胎|电池|车况|爱车|钥匙|授权|车辆管理|车主认证|哨兵|车辆概览",
        ),
        (
            "shop",
            "车型|门店|展厅|贷款|金融|计算|置换|购车|选配|参数|价格|配置|版本选择|选车|智选|二手车",
        ),
        (
            "brand",
            "发现|内容|车友|广场|推荐|公告|文章|官网|发布|活动|动态|视频|话题|品牌|邀请|帖子|专题",
        ),
        (
            "account",
            "设置|安全|我的|搜索|账户|消息|隐私|个人|关于|登录|服务管理|资质|协议|黑名单|会话|提示|名单",
        ),
        ("service", "服务"),
    ]
    ps = {p["id"]: p for p in db["screens"]}
    for s in db["states"]:
        n = ps[s["screen"]]["name"]
        s["inferredDomain"] = next(
            (
                "D-" + k
                for text in [n, s["group"], s["tab"]]
                for k, pattern in groups
                if re.search(pattern, text)
            ),
            "D-account",
        )
        s["attribution"] = "证据引用" if s["domains"] else "页面语义推定，待复核"
        if n in ["未识别空白页", "会话待核", "未识别加载页"]:
            s["attribution"] = "按采集上下文暂列，页面未明"
        s["businessState"] = next(
            (
                word
                for word in [
                    "已取消",
                    "已关闭",
                    "交易关闭",
                    "待开通",
                    "未开通",
                    "已结束",
                    "空态",
                    "无记录",
                    "无数据",
                    "未完成",
                    "已完成",
                    "失败",
                    "已通过",
                ]
                if word in s["state"]
            ),
            "未单独核实",
        )
        s["vehicle"] = (
            s["state"]
            if re.search("M[68]|授权车|离线", s["state"])
            else "未逐车确认" if "绑车 ·" in s["role"] else s["role"]
        )
