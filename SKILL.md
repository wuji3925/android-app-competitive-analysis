---
name: android-app-competitive-analysis
description: "Explore Android apps on a device, import screenshots, audit feature coverage, build or update a navigable evidence library, find task paths, or compare frozen app studies for a product decision. 安卓 App 全景探索、真机走查、断点补证、页面和业务架构、版本迭代、竞品分析和领导简报，含新能源汽车专项。"
---

# Android App 功能探索与竞品分析

按用户语言交付。**只有两步，可独立执行。** A 研究一个 App 并冻结证据。B 读取指定版本做对比与建议。仅要求建档时止于 A。已有资料包可直接 B。用户要全流程时先逐个完成 A，固定输入再做 B。已有汽车项目先看其 README 和归档要求，历史样本不自动代表当前状态。

## 开始前必查

1. 定位项目、授权范围、输入、写入目录和上版。读取[模型、执行环境与手机预检](references/agent-compatibility.md)。用本次实际接入的模型和工具做 `probe`、按题作答、`grade`，记录能力、限制、采用方式。历史导入用 `import`，离线对比用 `compare`，这两种均不连手机。未接入终端时按同页手工协议执行，禁止伪造预检或结果。
2. 现场 `live` 先核对设备、App 包名、版本、前台、账号、业务条件、截图和控件树。设备不可用则诊断接入，先做可开展的离线工作。无视觉时由人核对截图和遮挡。无可用感知时不自动操作。只允许已授权、目标唯一、后果明确的只读动作或本地可逆预览。暂停采集登录、验证码等秘密输入。不得为研究触发车控、授权、真实预约、付款、发送、发帖、解绑或订单变更。
3. 从本 Skill 目录运行 `python3 -B scripts/study.py --help`。项目数据写到安装目录之外。所有命令打印 JSON，失败非零退出。可用 `demo 新目录` 熟悉接口，合成演练不能代替设备、模型测试或产品观察。没有指定模型、Agent、云服务或特定工具名依赖。

## A · 一个 App 的知识库

- 读[覆盖策略](references/discovery.md)、[执行与字段](references/operations.md)和[截图归档](references/evidence-archive.md)。确定全量或指定专题。汽车全量用 `start --profile auto`，仅用户指定局部范围才用 `--only`。通用行业按[行业画像](references/industry-profiles.md)自建检查表。不要用汽车目录替代实际导航。
- 以 `next` 驱动待办。先枚举全部一级模块，再按页收集画面区域、独立入口与 16 项交互检查。沿真实业务走完安全终点，从业务候选、同义词、消息和历史记录反查页面，检查适用角色、对象状态和异常恢复。发现行业外功能立即建稳定编号。交错处理不同模块和任务，受阻分支单列条件，继续其余分支。按[收尾检查](references/single-run-completion.md)独立复查。
- 逐帧 `snap` 或导入 → 复核 → `frame` → `apply`。保留授权 App 的完整原始像素，不打码、不裁切、不缩放。系统弹窗或浮动通知用 `hold` 隔离，可仅遮系统区域，消失后同状态重截并关联。App 自身弹窗按业务状态原样留存。结构上级、实际前一步和业务归属分开。跳步用断点，禁止根据图片顺序猜测。
- 断线按[恢复协议](references/resume-protocol.md)。升级与补证按[增量更新](references/version-evolution.md)绑定 `--base`。历史旧包只读 `preview`。用 `freeze`、`verify` 交付单品库、真实页面层级与业务双视图、路径、证据、覆盖分母、缺口和版本变化。用 `find`、`route` 抽查从入口到结果的可读性。区分实走与图上推导、精确最长与搜索下界。没有证据不能推断“不具备”。
- 先落本地私有库。按用户选择保存本地、归档 GitHub 或两者。外发前单独核对授权、目标仓库可见性、文本和原图范围，上传后回读。同步工具不包含新采集的资料。

## B · 固定资料包的竞品决策

- 读[比较与汇报](references/comparison.md)。先核对决策问题、主 App、对照组、输入摘要和范围。只读固定包，不连手机、不修改 A、不以公开资料填真机缺口。
- 比较同用户目标、角色、对象状态、平台和结果，标明版本、日期、任务起点和证明层级。分列直接可比、仅限已见维度、证据不足。按[分析方法](references/research-and-synthesis.md)评议信息架构、交互、视觉、业务帮助和恢复。每条建议有双方证据、影响假设、取舍和验证方法。无主 App 只做横向比较，切换主 App 必须重新评议。
- 用 `compare` 生成必交的领导简报、证据明细、矩阵及补测单。人工检查前三条是否真正回答决策问题。有缺口返回 A 的具体条件，不虚构分数、效果或优劣。项目另要求可编辑 PPTX 等格式时，按项目标准补齐并验收。

交付时给出可打开的入口、实际执行条件、核验分子与分母、未覆盖条件和复测顺序。不得承诺黑盒绝对穷尽。复用请求见[启动模板](references/task-prompt-template.md)。
