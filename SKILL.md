---
name: android-app-competitive-analysis
description: "Explore Android apps on a device, import screenshots, audit feature coverage, build or update a navigable evidence library, find task paths, or compare frozen app studies. 安卓 App 全景探索、真机走查、断点补证、页面与业务架构、版本迭代、竞品分析和领导简报。含新能源汽车专项、双模型选型、截图证据复用、操作回执、盲测和含返工用量验收。"
---

# Android App 功能探索与竞品分析

按用户语言交付。**A 研究一个 App 并冻结证据，B 用固定版本做竞品决策。** 仅建档止于 A，已有资料包可直接 B。全流程先逐个完成 A。汽车项目先读其 README 与归档要求。历史样本不自动代表当前版本。

## 开始前

1. 核对授权、资料、写入位置和上版。按[预检](references/agent-compatibility.md)对本轮实际使用的模型和工具做 `probe`、作答、`grade`。现场选 `live`，历史导入选 `import`，离线比较选 `compare`。后两者不连手机。记录能力限制，无终端按同页手工协议。
2. 现场核实设备、包名、版本、前台、身份、业务条件、原图和控件树。无法感知不自动操作，先做离线工作。限已授权、目标唯一、后果明确的只读动作或本地可逆预览。登录和秘密输入时暂停采集。禁止为研究触发车控、授权、真实预约、交易、外发、解绑或订单变更。问答、会话、服务建议、热搜等可能隐性外发或留痕，停在入口。点按按[操作回执](references/field-events.md)核实当下区域、控件原文和实际行为。
3. 从 Skill 根目录运行 `python3 -B scripts/study.py --help`。命令输出 JSON，失败非零退出。项目数据留在安装目录外。可用 `demo 新目录` 熟悉接口。合成材料不能证明设备、模型或产品表现。

## 默认节省 token

- 去重、路径、审计、渲染交脚本。普通记录用轻量文本，单页核图用通过实测的轻量视觉，分支、独立复核和业务建议用标准档。强档仅核对证据齐备的局部难点。缺图、缺条件或有风险就保留缺口。没有合格视觉时逐图人工核对。
- 多模型、预算或能力不足时按[分阶段选型和降级](references/model-routing.md)使用 `dispatch` 和 `usage`。由宿主选模型、限额和记账，只有一个执行者操作手机与写入。只给当前任务、证据编号、变化和边界。按需读对应章节，避免每帧重传全文、全库和重复图片。一次重试仍失败就交接，不重放手机动作。
- **现场**按[操作回执](references/field-events.md)记录每次事件，先核对同批事实卡，重复画面保留新帧与新回执。**批量截图**用[离线回放](references/replay.md)先分包再读图。轻量视觉只读独立原图，标准模型先审短事实，分歧才回图。下游用 `replay inspect` 只查指定目标、访问或争议。缺直证时用 `--text` 反查同义词和面板，再看相关原图。普通回放的推测不能当实走。比较策略用[配对验收](references/paired-study.md)检查完整分母、漏项与含返工总量。
- **已有现场回执**优先用 `replay prepare` 和 `replay start --journal`。本地绑定每次输入，轻量视觉只读新画面，标准档反查业务。优先补核入口与状态含义混淆的目标，小批可先设 `--goal-review 6`。有正式答卷用 `replay extend` 单开修订。验证机制时按[独立录屏协议](references/video-audit.md)用同批纯截图对照，给出含预检和返工的总量。

## A · 单 App 知识库

- 按[覆盖策略](references/discovery.md)和[执行接口](references/operations.md)明确分母。汽车全量用 `start --profile auto`，仅指定专题用 `--only`。其他行业按[行业画像](references/industry-profiles.md)建检查表。先扫全部一级导航，再逐页查区域、独立入口和 16 类交互。按业务、同义词、历史记录、角色与对象状态反查，走到安全终点并检查异常恢复。独有功能加稳定编号。受阻单列，继续其他分支。
- 日常用 `next "$RUN" --brief` 取待办。现场先 `snap`、核图、`frame` 登记首帧。同名控件以区域加原文标记。驱动能取坐标时，在 `begin` 记录目标范围，`sent` 留实际触点。之后每步 `event begin` → 唯一执行者实际操作或观察 → `event sent` → `snap` → 核图 → `frame --event … --outcome …`。用 `apply` 补业务和复核记录。按[截图归档](references/evidence-archive.md)保留授权 App 完整原图，不打码、不裁切、不缩放。系统遮挡用 `hold` 隔离，可仅遮系统区域，消失后同状态重截并关联。App 弹窗原样保留。分开记录结构上级、实际前帧、业务归属。跳步留断点。
- [断线恢复](references/resume-protocol.md)。[升级与补证](references/version-evolution.md)用 `--base`，旧包只读 `preview`。收尾用 `next "$RUN" --all` 本地全查和[两轮独立复核](references/single-run-completion.md)。`freeze`、`verify` 后交付页面与业务双视图、路径、证据、覆盖、缺口和版本变化。用 `find`、`route` 的 `--brief` 抽查。区分实走与推导、精确最长与搜索下界。
- 在核验后的包上运行 [coverage 与字段复核](references/field-comparisons.md)。分别交付业务分母、角色条件、逐页检查、入口风险、未关联帧和带出处的关键读数。用 [revisit](references/single-run-completion.md) 复查同名入口和不同状态的遗漏，保留各自 ID。用 `coverage-map` 查看逐页核验表及控件前后帧，区分滑动抽样、连续重复、末端实证、受阻和待核。局部卡片和灰显项只登记可见部分，不能据此点按。
- 先落本地私有库。按用户选择本地、GitHub 或两者。外发单独核对仓库可见性、授权、文字和原图范围，上传后回读。同步工具不包含新采集的资料。

## B · 离线竞品决策

- 按[比较与汇报](references/comparison.md)固定决策问题、主 App、对照组、输入摘要和范围。只读固定包，不连手机、不改 A、不以公开材料填补真机缺口。
- `compare` 生成矩阵，用 `focus` 每次核对一项。对齐目标、角色、对象状态、平台、日期、起终点和证据层级。分列直接可比、仅限已见维度、证据不足。按[分析方法](references/research-and-synthesis.md)评议信息架构、交互、视觉、业务帮助和恢复。每条建议有双方证据、影响假设、取舍与验证方法。无主 App 只横向比较，换主 App 重新评议。
- 再用 `compare` 输出必交的领导简报、明细、矩阵及补测单。核对前三条是否回答决策问题。项目另要求可编辑 PPTX 等格式时按标准补齐。缺证回 A 补测，不虚构效果、排名或功能缺失。

交付入口、实际条件、核验分子与分母、缺口和复测顺序。报告已知用量和返工，未知不填零。不承诺黑盒绝对穷尽。[启动模板](references/task-prompt-template.md)
