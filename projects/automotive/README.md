# 汽车 App 竞品分析

**2026-12-27 · 鸿蒙智行与五款汽车 App**　[研究与七份报告](comparisons/20261227_hima-por-mi-nio-xp-li_purchase-ownership/README.md) · [六款知识库](竞品知识库/README.md) · [19 项建议](comparisons/20261227_hima-por-mi-nio-xp-li_purchase-ownership/建议与验证.csv) · [下载全部原图与离线知识库](atlas/20261227-six-apps/README.md)

本批含经用户明确授权在此公开仓库发布的实机原图和记录，可能涉及账号、车辆、位置及会话。再次传播前请核对权限。

## 先选任务，再检查执行条件

[Skill 入口](../../SKILL.md) · [模型选型与手机接入](../../references/agent-compatibility.md) · [执行示例](../../references/operations.md) · [已验范围](STATUS.md) · [下一次验收](ROADMAP.md)

1. **A 研究一个 App。** 现场用 `live`，旧图导入用 `import`。先做 `probe` 和 `grade`，再按[全量策略](../../references/discovery.md)检查实际页面、控件、业务、角色、状态和异常恢复。授权 App 原图不打码。交付交互式页面层级与业务架构，列出可证实的最短、最长走法和断点。更新只重查受影响分支，历史结论保留来源。
2. **B 离线比较。** 用 `compare` 预检，选定固定资料包、决策问题及主 App。按[对比方法](../../references/comparison.md)交付领导简报、证据明细、矩阵及补测单。每项建议关联双方证据和验证方法。正式项目要求的可编辑 PPTX 另行制作和验收。

先看[分阶段选型与用量控制](../../references/model-routing.md)。盘点和计算交给脚本。普通登记用轻量文本，原图由通过样图验收的视觉模型或人工核对。分支、复核和业务建议用标准档。只有局部争议才考虑强档。单模型可调推理和输出上限，多个模型由同一个执行者分配。额度不足保留检查点和未查分母。现场动作与外发权限保持不变。

在 Skill 根目录用 Python 3.9+ 执行 `python3 -B scripts/study.py demo 新目录`，即可离线演练两个虚构品牌。打开新目录中的 `routing/index.html`，按任务、条件和输入量试算模型与额度。已有汽车材料用 `python3 -B scripts/study.py audit-archive 项目目录` 校验批次清单，再按[历史回放和更新](../../references/version-evolution.md)打开指定版本。

## 鸿蒙智行 · 2026-12-20

[复核报告](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/README.md) · [逐项查图](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/查图.md) · [39 项缺口](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/gaps.csv) · [简报](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/复核简报.pdf)

53 项已逐项复核。新增 9 项直接查看，累计 **84/128**。另有 5 项查到规则，39 项待补。两轮独立复查已完成，在线工作台 v14 保留历史样本。

[E1–598](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r03/README.md) · [E599–1078](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r04/README.md)　1,072 帧真机、6 帧模拟器，原图经本人授权公开，含个人、车辆及位置等信息。

[业务主线](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1) · [逐页复核](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r06&board=1&scope=review) · [全部层级](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1&scope=all) · [功能架构总图](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=features&batch=r06) · [逐层查看入口](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&slot=0&channel=recommend)

[页面主表](https://wuji3925.github.io/android-app-competitive-analysis/pages.csv) · [未绑车页面图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r03.svg) · [已绑车页面图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r06.svg) · [补采页面图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r04.svg)

[各 App 资料总览](竞品知识库/README.md) · [同步与命名规范](../../governance/README.md) · [Skill 首页](../../README.md)

[只读汇报版](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [对照与口径](atlas/汇报版验收.md) · [优先补证](atlas/output/优先补证清单.csv)。可直接分享汇报链接，也可下载[无图汇报单文件](atlas/output/汇报版.html)离线打开。

**[鸿蒙智行 · 在线工作台](https://wuji3925.github.io/android-app-competitive-analysis/)**　[五栏平铺](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&map=all) · [App 版本归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v14/README.md) · [无图版](https://wuji3925.github.io/android-app-competitive-analysis/share.html)　仓库公开，实机截图含个人信息。

[信息架构工作台 · 2026-12-15](atlas/README.md)　按角色、采样批次展开五栏。查看[逐边验收](atlas/页面架构验收.md)与[去敏工作台](atlas/output/可转发·去敏工作台.html)。Android 3.0.4.260 绑车离线样本按 r06 核查，66/128 项达标。本地研究版可查 r07。[工作台 v14](https://wuji3925.github.io/android-app-competitive-analysis/) 已上线，公开展示节点对应的实机画面，另有[无图去敏版](https://wuji3925.github.io/android-app-competitive-analysis/share.html)。

**鸿蒙智行 · [r07 原尺寸截图](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261215/r07/README.md)**　2026-12-15 汇总六版 1,036 张原尺寸截图，1,003 张保留原文件，33 张仅遮挡弹出消息通知。含账号与车辆信息。该图库对应的走查报告为 r06，核验进度不变。

阶段一建立可独立复用的单 App 洞察档案，阶段二选择主 App 和比较对象生成竞品报告。本目录存放需求、执行提示词与实物材料。安卓采集与 PPT 生成的实施要求见需求架构。

| 入口 | 内容 |
|---|---|
| [需求架构](汽车App竞品分析需求架构.md) · [Sol 执行提示词](Sol汽车App竞品分析执行提示词.md) | 两阶段研究流程与执行要求 |
| [资料归档规则](资料归档规则.md) | 目录、命名、版本、证据索引和 GitHub 同步 |
| [鸿蒙智行](竞品知识库/鸿蒙智行/README.md) | 2026-12-15 更新。[绑车账号 r06](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261215/r06/README.md) 已完成两轮独立复查，66/128 项达到目标。[其余 62 项及复测条件](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261215/r06/gaps.csv) |
| [理想汽车](竞品知识库/理想汽车/README.md) | 购车及试驾报告历史截图 |
| [鸿蒙智行与理想汽车对比](comparisons/20261208_hima-li_purchase-test-drive/README.md) | 既有竞品报告与输入资料入口 |
